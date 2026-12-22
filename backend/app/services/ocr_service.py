import logging
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.models.citizen_document import CitizenDocument
from app.models.document_extracted_data import DocumentExtractedData
from app.models.document_ocr_job import DocumentOcrJob
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.ocr_repository import OcrRepository
from app.schemas.ocr import (
    OCR_AUTHENTICITY_DISCLAIMER,
    ConfirmedAutofillRecord,
    ConfirmedAutofillResponse,
    OcrExtractedDataResponse,
    OcrJobDetailResponse,
    OcrJobListResponse,
    OcrJobSummaryResponse,
    OcrProcessingStatusEnum,
    OcrReviewStatusEnum,
    OcrValidationSummary,
    get_field_specs_for_document_type,
    validate_submitted_field_map,
)
from app.services.file_storage_service import FileStorageBackend, get_file_storage_service
from app.services.ocr_engine_service import OCREngineUnavailableError, OcrEngineService
from app.services.ocr_extraction_service import OcrExtractionService
from app.services.ocr_preprocessing_service import OcrPreprocessingService

logger = logging.getLogger(__name__)


def _compute_effective_fields(record: DocumentExtractedData) -> dict[str, Any]:
    """Compute effective current values while keeping raw vs edited vs confirmed distinct."""
    if record.is_confirmed and record.confirmed_fields is not None:
        return dict(record.confirmed_fields)
    merged = dict(record.raw_extracted_fields or {})
    for key, val in (record.citizen_edited_fields or {}).items():
        merged[key] = val
    return merged


def _to_extracted_data_response(record: DocumentExtractedData) -> OcrExtractedDataResponse:
    specs = get_field_specs_for_document_type(record.document_type)
    effective = _compute_effective_fields(record)
    val_summary = OcrValidationSummary.model_validate(record.validation_summary or {})
    return OcrExtractedDataResponse(
        id=record.id,
        ocr_job_id=record.ocr_job_id,
        document_id=record.document_id,
        document_type=record.document_type,
        raw_extracted_fields=dict(record.raw_extracted_fields or {}),
        citizen_edited_fields=dict(record.citizen_edited_fields or {}),
        confirmed_fields=(
            dict(record.confirmed_fields) if record.confirmed_fields is not None else None
        ),
        effective_fields=effective,
        field_specs=specs,
        field_metadata=dict(record.field_metadata or {}),
        validation_summary=val_summary,
        review_status=record.review_status,
        is_confirmed=record.is_confirmed,
        confirmed_at=record.confirmed_at,
    )


def _to_job_summary(job: DocumentOcrJob) -> OcrJobSummaryResponse:
    doc: CitizenDocument | None = job.document
    rec: DocumentExtractedData | None = job.extracted_record
    return OcrJobSummaryResponse(
        id=job.id,
        document_id=job.document_id,
        document_title=doc.document_title if doc else "Citizen Document",
        document_type=job.document_type,
        ocr_engine=job.ocr_engine,
        extraction_method=job.extraction_method,
        processing_status=job.processing_status,
        page_count=job.page_count,
        confidence_score=job.confidence_score,
        low_confidence_flag=job.low_confidence_flag,
        review_status=rec.review_status if rec else None,
        is_confirmed=rec.is_confirmed if rec else False,
        error_message=job.error_message,
        processed_at=job.processed_at,
    )


def _to_job_detail(job: DocumentOcrJob) -> OcrJobDetailResponse:
    doc: CitizenDocument | None = job.document
    summary = _to_job_summary(job)
    return OcrJobDetailResponse(
        **summary.model_dump(),
        original_filename=doc.original_filename if doc else "",
        mime_type=doc.mime_type if doc else "",
        preprocessing_steps=list(job.preprocessing_steps or []),
        extracted_text=job.extracted_text,
        ocr_warnings=list(job.ocr_warnings or []),
        extracted_data=(
            _to_extracted_data_response(job.extracted_record)
            if job.extracted_record
            else None
        ),
        authenticity_disclaimer=OCR_AUTHENTICITY_DISCLAIMER,
    )


class OcrService:
    """Orchestrates Module 6 OCR extraction, structured validation, citizen review, and Module 7 handoff."""

    def __init__(
        self,
        doc_repo: DocumentRepository,
        ocr_repo: OcrRepository,
        storage: FileStorageBackend | None = None,
        preprocessing_service: OcrPreprocessingService | None = None,
        engine_service: OcrEngineService | None = None,
        extraction_service: OcrExtractionService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.doc_repo = doc_repo
        self.ocr_repo = ocr_repo
        self.storage = storage or get_file_storage_service()
        self.preprocessing = preprocessing_service or OcrPreprocessingService(self.settings)
        self.engine = engine_service or OcrEngineService(self.settings)
        self.extractor = extraction_service or OcrExtractionService(settings=self.settings)

    def _require_owned_document(self, user: User, document_id: UUID) -> CitizenDocument:
        doc = self.doc_repo.get_by_id_and_user(document_id, user.id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        return doc

    def _require_owned_job(self, user: User, job_id: UUID) -> DocumentOcrJob:
        job = self.ocr_repo.get_job_by_id_and_user(job_id, user.id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="OCR job not found.",
            )
        return job

    def process_document(
        self,
        *,
        user: User,
        document_id: UUID,
        document_type_override: str | None = None,
        use_llm_override: bool | None = None,
        auto_confirm: bool = False,
    ) -> OcrJobDetailResponse:
        """Execute OCR & structured extraction on a Module 5 private document."""
        doc = self._require_owned_document(user, document_id)
        target_doc_type = document_type_override or doc.document_type

        file_bytes = self.storage.read_private_file(doc.storage_key)

        now = datetime.now(timezone.utc)
        ocr_text = ""
        confidence: float | None = None
        engine_name = self.settings.OCR_PRIMARY_ENGINE
        extraction_method = "image_ocr"
        page_count = 1
        preprocessing_steps: list[str] = []
        warnings: list[str] = []
        low_confidence = False

        try:
            prep = self.preprocessing.prepare_document(
                file_bytes=file_bytes,
                mime_type=doc.mime_type,
            )
            page_count = prep.page_count
            extraction_method = prep.extraction_method
            preprocessing_steps = list(prep.preprocessing_steps)
            warnings.extend(prep.warnings)

            if prep.is_digital_pdf and prep.digital_text:
                ocr_text = prep.digital_text
                engine_name = "pymupdf_text"
                confidence = 100.0
            else:
                ocr_out = self.engine.extract_text_from_images(prep.images)
                ocr_text = ocr_out.text
                confidence = ocr_out.confidence
                engine_name = ocr_out.engine_name
                warnings.extend(ocr_out.warnings)
                low_confidence = bool(
                    confidence is not None and confidence < self.settings.OCR_MIN_CONFIDENCE
                )
        except OCREngineUnavailableError as exc:
            failed_job = DocumentOcrJob(
                document_id=doc.id,
                user_id=user.id,
                document_type=target_doc_type,
                ocr_engine=engine_name,
                extraction_method=extraction_method,
                processing_status=OcrProcessingStatusEnum.FAILED.value,
                page_count=page_count,
                preprocessing_steps=preprocessing_steps,
                extracted_text=None,
                confidence_score=None,
                low_confidence_flag=False,
                ocr_warnings=warnings,
                error_message=str(exc),
                processed_at=now,
            )
            saved_failed = self.ocr_repo.create_job(failed_job)
            saved_failed.document = doc
            logger.warning("OCR unavailable for doc_id=%s: %s", doc.id, exc)
            return _to_job_detail(saved_failed)
        except Exception as exc:
            failed_job = DocumentOcrJob(
                document_id=doc.id,
                user_id=user.id,
                document_type=target_doc_type,
                ocr_engine=engine_name,
                extraction_method=extraction_method,
                processing_status=OcrProcessingStatusEnum.FAILED.value,
                page_count=page_count,
                preprocessing_steps=preprocessing_steps,
                extracted_text=None,
                confidence_score=None,
                low_confidence_flag=False,
                ocr_warnings=warnings,
                error_message=f"Document processing failed: {exc}",
                processed_at=now,
            )
            saved_failed = self.ocr_repo.create_job(failed_job)
            saved_failed.document = doc
            logger.error("OCR processing failed for doc_id=%s: %s", doc.id, exc)
            return _to_job_detail(saved_failed)

        pipeline_res = self.extractor.extract_and_validate(
            document_type=target_doc_type,
            ocr_text=ocr_text,
            ocr_confidence=confidence,
            use_llm_override=use_llm_override,
        )

        if not ocr_text.strip():
            warnings.append(
                "No readable text was extracted from this file. You can manually enter fields below."
            )

        confirmed_fields: dict[str, Any] | None = None
        is_confirmed = False
        confirmed_at: datetime | None = None
        review_status = OcrReviewStatusEnum.PENDING_REVIEW.value
        processing_status = OcrProcessingStatusEnum.NEEDS_REVIEW.value
        field_metadata = dict(pipeline_res.field_metadata or {})

        if auto_confirm:
            raw_fields = dict(pipeline_res.raw_extracted_fields or {})
            has_any_value = any(v is not None and v != "" for v in raw_fields.values())
            if has_any_value:
                try:
                    validated_effective = validate_submitted_field_map(target_doc_type, raw_fields)
                except ValueError:
                    validated_effective = {
                        k: v for k, v in raw_fields.items() if v is not None and v != ""
                    }
                confirmed_fields = validated_effective
                is_confirmed = True
                confirmed_at = now
                review_status = OcrReviewStatusEnum.CONFIRMED.value
                processing_status = OcrProcessingStatusEnum.CONFIRMED.value
                for spec in get_field_specs_for_document_type(target_doc_type):
                    key = spec["key"]
                    val = validated_effective.get(key)
                    if val is not None and val != "" and key in field_metadata:
                        meta = dict(field_metadata[key])
                        meta["status"] = "confirmed"
                        meta["message"] = "Automatically extracted from uploaded document."
                        field_metadata[key] = meta

        job = DocumentOcrJob(
            document_id=doc.id,
            user_id=user.id,
            document_type=target_doc_type,
            ocr_engine=engine_name,
            extraction_method=extraction_method,
            processing_status=processing_status,
            page_count=page_count,
            preprocessing_steps=preprocessing_steps,
            extracted_text=ocr_text,
            confidence_score=confidence,
            low_confidence_flag=low_confidence,
            ocr_warnings=warnings,
            error_message=None,
            processed_at=now,
        )
        saved_job = self.ocr_repo.create_job(job)

        extracted_rec = DocumentExtractedData(
            ocr_job_id=saved_job.id,
            document_id=doc.id,
            user_id=user.id,
            document_type=target_doc_type,
            raw_extracted_fields=pipeline_res.raw_extracted_fields,
            citizen_edited_fields={},
            confirmed_fields=confirmed_fields,
            field_metadata=field_metadata,
            validation_summary=pipeline_res.validation_summary,
            review_status=review_status,
            is_confirmed=is_confirmed,
            confirmed_at=confirmed_at,
        )
        saved_rec = self.ocr_repo.create_extracted_data(extracted_rec)
        saved_job.document = doc
        saved_job.extracted_record = saved_rec

        logger.info(
            "OCR extraction complete: job_id=%s doc_id=%s engine=%s",
            saved_job.id,
            doc.id,
            engine_name,
        )
        return _to_job_detail(saved_job)

    def list_my_jobs(self, *, user: User) -> OcrJobListResponse:
        jobs = self.ocr_repo.list_jobs_by_user(user.id)
        return OcrJobListResponse(
            items=[_to_job_summary(j) for j in jobs],
            total=len(jobs),
        )

    def list_document_history(self, *, user: User, document_id: UUID) -> OcrJobListResponse:
        self._require_owned_document(user, document_id)
        jobs = self.ocr_repo.list_jobs_by_document_and_user(document_id, user.id)
        return OcrJobListResponse(
            items=[_to_job_summary(j) for j in jobs],
            total=len(jobs),
        )

    def get_job_detail(self, *, user: User, job_id: UUID) -> OcrJobDetailResponse:
        job = self._require_owned_job(user, job_id)
        return _to_job_detail(job)

    def _apply_citizen_edits(
        self,
        *,
        record: DocumentExtractedData,
        submitted_fields: dict[str, Any],
    ) -> dict[str, Any]:
        try:
            normalized = validate_submitted_field_map(record.document_type, submitted_fields)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc

        raw = dict(record.raw_extracted_fields or {})
        edited = dict(record.citizen_edited_fields or {})
        metadata = dict(record.field_metadata or {})
        specs = get_field_specs_for_document_type(record.document_type)

        for key, new_val in normalized.items():
            raw_val = raw.get(key)
            if new_val != raw_val:
                edited[key] = new_val
            elif key in edited and new_val == raw_val:
                edited.pop(key, None)

        effective = {**raw, **edited}
        missing_fields: list[str] = []
        for spec in specs:
            key = spec["key"]
            val = effective.get(key)
            is_req = bool(spec.get("required", False))
            meta = dict(metadata.get(key, {}))
            if val is None or (isinstance(val, str) and not val.strip()):
                if is_req:
                    missing_fields.append(key)
                meta["status"] = "missing"
                meta["source"] = "missing"
                meta["message"] = "Field not yet provided."
            elif key in edited:
                was_missing = raw.get(key) is None
                meta["source"] = "manual" if was_missing else "citizen_edited"
                meta["status"] = "edited"
                meta["message"] = (
                    "Entered manually by citizen."
                    if was_missing
                    else "Corrected by citizen during review."
                )
            else:
                meta["source"] = "ocr"
                if meta.get("status") in {"invalid", "unreadable"}:
                    meta["status"] = "extracted"
            metadata[key] = meta

        record.citizen_edited_fields = edited
        record.field_metadata = metadata
        record.validation_summary = {
            "is_valid": len(missing_fields) == 0,
            "missing_fields": missing_fields,
            "unreadable_fields": [],
            "invalid_fields": {},
            "warnings": list((record.validation_summary or {}).get("warnings", [])),
        }
        return effective

    def save_review_draft(
        self,
        *,
        user: User,
        job_id: UUID,
        fields: dict[str, Any],
    ) -> OcrJobDetailResponse:
        """Save citizen-corrected or manually entered field values without overwriting raw OCR."""
        job = self._require_owned_job(user, job_id)
        if not job.extracted_record:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This failed OCR job has no extracted record to edit. Re-run OCR first.",
            )

        rec = job.extracted_record
        self._apply_citizen_edits(record=rec, submitted_fields=fields)
        rec.review_status = OcrReviewStatusEnum.DRAFT_SAVED.value
        rec.is_confirmed = False
        rec.confirmed_fields = None
        rec.confirmed_at = None
        self.ocr_repo.save_extracted_data(rec)

        job.processing_status = OcrProcessingStatusEnum.NEEDS_REVIEW.value
        saved_job = self.ocr_repo.save_job(job)
        saved_job.extracted_record = rec
        logger.info("OCR draft review saved: job_id=%s", job_id)
        return _to_job_detail(saved_job)

    def confirm_extracted_data(
        self,
        *,
        user: User,
        job_id: UUID,
        fields: dict[str, Any] | None = None,
        acknowledge_accuracy: bool = True,
    ) -> OcrJobDetailResponse:
        """Explicitly confirm reviewed structured fields for Module 7 Auto-Fill (never auto-overwrites CitizenProfile)."""
        if not acknowledge_accuracy:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Explicit citizen confirmation is required.",
            )

        job = self._require_owned_job(user, job_id)
        if not job.extracted_record:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No extracted record exists for this OCR job.",
            )

        rec = job.extracted_record
        if fields is not None:
            effective = self._apply_citizen_edits(record=rec, submitted_fields=fields)
        else:
            effective = _compute_effective_fields(rec)

        # Final validation pass over all effective fields before locking confirmed snapshot
        try:
            validated_effective = validate_submitted_field_map(rec.document_type, effective)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc

        metadata = dict(rec.field_metadata or {})
        for spec in get_field_specs_for_document_type(rec.document_type):
            key = spec["key"]
            val = validated_effective.get(key)
            meta = dict(metadata.get(key, {}))
            if val is not None and val != "":
                meta["status"] = "confirmed"
                meta["message"] = (
                    "Confirmed by citizen (edited from OCR)."
                    if key in (rec.citizen_edited_fields or {})
                    else "Confirmed by citizen from OCR extraction."
                )
            metadata[key] = meta

        rec.confirmed_fields = validated_effective
        rec.field_metadata = metadata
        rec.is_confirmed = True
        rec.confirmed_at = datetime.now(timezone.utc)
        rec.review_status = OcrReviewStatusEnum.CONFIRMED.value
        self.ocr_repo.save_extracted_data(rec)

        job.processing_status = OcrProcessingStatusEnum.CONFIRMED.value
        saved_job = self.ocr_repo.save_job(job)
        saved_job.extracted_record = rec
        logger.info("OCR extracted data confirmed by citizen: job_id=%s", job_id)
        return _to_job_detail(saved_job)

    def get_confirmed_autofill_data(self, *, user: User) -> ConfirmedAutofillResponse:
        """Return confirmed OCR structured records ready for Module 7 Auto-Fill consumption."""
        confirmed_records = self.ocr_repo.list_confirmed_by_user(user.id)
        output_records: list[ConfirmedAutofillRecord] = []
        merged_fields: dict[str, Any] = {}

        # Records come newest first; merge oldest->newest so latest confirmed document wins cleanly
        for rec in reversed(confirmed_records):
            fields = dict(rec.confirmed_fields or {})
            for k, v in fields.items():
                if v is not None and v != "":
                    merged_fields[k] = v

        for rec in confirmed_records:
            output_records.append(
                ConfirmedAutofillRecord(
                    ocr_job_id=rec.ocr_job_id,
                    document_id=rec.document_id,
                    document_title=(
                        rec.document.document_title if rec.document else "Citizen Document"
                    ),
                    document_type=rec.document_type,
                    confirmed_fields=dict(rec.confirmed_fields or {}),
                    confirmed_at=rec.confirmed_at or rec.updated_at,
                )
            )

        return ConfirmedAutofillResponse(
            citizen_user_id=user.id,
            records=output_records,
            merged_autofill_fields=merged_fields,
        )
