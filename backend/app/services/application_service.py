import logging
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status

from app.models.citizen_application import CitizenApplication
from app.models.scheme_application_form import SchemeApplicationForm
from app.models.user import User
from app.rag.seed_application_forms import ensure_form_for_scheme
from app.repositories.application_repository import ApplicationRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.ocr_repository import OcrRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.application import (
    APPLICATION_PREPARATION_DISCLAIMER,
    ApplicationPreviewResponse,
    ApplicationStatusEnum,
    ApplicationValidationSummary,
    CitizenApplicationDetailResponse,
    CitizenApplicationListResponse,
    CitizenApplicationSummaryResponse,
    FieldProvenanceSourceEnum,
    FormFieldDefinitionResponse,
    FormSectionSchema,
    PreviewDocumentReference,
    PreviewFieldItem,
    PreviewSectionGroup,
    SchemeApplicationFormResponse,
    SchemeFormSummaryResponse,
)
from app.services.application_mapping_service import (
    compute_autofill_for_form,
    get_source_label,
    validate_application_fields,
)
from app.services.document_requirement_service import DocumentRequirementService
from app.services.file_storage_service import FileStorageBackend

logger = logging.getLogger(__name__)


def _to_form_summary(form: SchemeApplicationForm) -> SchemeFormSummaryResponse:
    scheme = form.scheme
    return SchemeFormSummaryResponse(
        id=form.id,
        scheme_id=form.scheme_id,
        scheme_name=scheme.scheme_name if scheme else form.form_name,
        scheme_code=scheme.scheme_code if scheme else None,
        category=scheme.category if scheme else "General",
        department=scheme.department if scheme else "",
        form_name=form.form_name,
        form_description=form.form_description,
        total_fields=len(form.fields or []),
        form_version=form.form_version,
    )


def _to_form_response(form: SchemeApplicationForm) -> SchemeApplicationFormResponse:
    base = _to_form_summary(form)
    return SchemeApplicationFormResponse(
        **base.model_dump(),
        sections=[FormSectionSchema.model_validate(s) for s in (form.sections or [])],
        fields=[FormFieldDefinitionResponse.model_validate(f) for f in (form.fields or [])],
    )


def _compute_autofill_stats(field_sources: dict[str, Any]) -> dict[str, int]:
    stats = {
        "citizen_profile": 0,
        "confirmed_ocr": 0,
        "manual_or_edited": 0,
        "empty": 0,
    }
    for meta in (field_sources or {}).values():
        src = (meta or {}).get("source", FieldProvenanceSourceEnum.EMPTY.value)
        if src == FieldProvenanceSourceEnum.CITIZEN_PROFILE.value:
            stats["citizen_profile"] += 1
        elif src == FieldProvenanceSourceEnum.CONFIRMED_OCR.value:
            stats["confirmed_ocr"] += 1
        elif src in {
            FieldProvenanceSourceEnum.MANUAL.value,
            FieldProvenanceSourceEnum.EDITED_FROM_PROFILE.value,
            FieldProvenanceSourceEnum.EDITED_FROM_OCR.value,
        }:
            stats["manual_or_edited"] += 1
        else:
            stats["empty"] += 1
    return stats


def _to_application_summary(app_obj: CitizenApplication) -> CitizenApplicationSummaryResponse:
    return CitizenApplicationSummaryResponse(
        id=app_obj.id,
        scheme_id=app_obj.scheme_id,
        scheme_name=app_obj.scheme.scheme_name if app_obj.scheme else "Government Scheme",
        form_name=app_obj.form.form_name if app_obj.form else "Application Form",
        status=app_obj.status,
        completion_percentage=app_obj.completion_percentage,
        citizen_acknowledged=app_obj.citizen_acknowledged,
        confirmed_at=app_obj.confirmed_at,
        created_at=app_obj.created_at,
        updated_at=app_obj.updated_at,
    )


def _to_application_detail(app_obj: CitizenApplication) -> CitizenApplicationDetailResponse:
    summary = _to_application_summary(app_obj)
    return CitizenApplicationDetailResponse(
        **summary.model_dump(),
        form=_to_form_response(app_obj.form),
        field_values=dict(app_obj.field_values or {}),
        field_sources=dict(app_obj.field_sources or {}),
        validation_summary=ApplicationValidationSummary.model_validate(
            app_obj.validation_summary or {}
        ),
        autofill_stats=_compute_autofill_stats(app_obj.field_sources or {}),
        disclaimer=APPLICATION_PREPARATION_DISCLAIMER,
    )


class ApplicationService:
    """Orchestrates scheme-specific application forms, Module 2/6 auto-fill, drafts, and previews."""

    def __init__(
        self,
        app_repo: ApplicationRepository,
        scheme_repo: SchemeRepository,
        profile_repo: ProfileRepository,
        ocr_repo: OcrRepository,
        doc_repo: DocumentRepository,
        doc_req_repo: DocumentRequirementRepository,
        storage: FileStorageBackend | None = None,
    ) -> None:
        self.app_repo = app_repo
        self.scheme_repo = scheme_repo
        self.profile_repo = profile_repo
        self.ocr_repo = ocr_repo
        self.doc_repo = doc_repo
        self.doc_req_repo = doc_req_repo
        self.storage = storage

    def _require_scheme(self, scheme_id: UUID):
        scheme = self.scheme_repo.get_by_id(scheme_id)
        if not scheme or not scheme.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Government scheme not found.",
            )
        return scheme

    def _require_owned_application(self, user: User, application_id: UUID) -> CitizenApplication:
        app_obj = self.app_repo.get_application_by_id_and_user(application_id, user.id)
        if not app_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application draft not found.",
            )
        return app_obj

    def list_available_forms(self) -> list[SchemeFormSummaryResponse]:
        # Ensure all active schemes have at least a form definition
        schemes, _ = self.scheme_repo.list_schemes(active_only=True, limit=100)
        for s_sum in schemes:
            if not self.app_repo.get_form_by_scheme_id(s_sum.id):
                full_scheme = self.scheme_repo.get_by_id(s_sum.id)
                if full_scheme:
                    ensure_form_for_scheme(self.app_repo.db, full_scheme)
        forms = self.app_repo.list_active_forms()
        return [_to_form_summary(f) for f in forms]

    def get_scheme_form(self, scheme_id: UUID) -> SchemeApplicationFormResponse:
        scheme = self._require_scheme(scheme_id)
        form = self.app_repo.get_form_by_scheme_id(scheme.id)
        if not form:
            form = ensure_form_for_scheme(self.app_repo.db, scheme)
        return _to_form_response(form)

    def start_or_resume_application(
        self,
        *,
        user: User,
        scheme_id: UUID,
        reuse_existing_draft: bool = True,
    ) -> CitizenApplicationDetailResponse:
        from app.agents.document_autofill import run_retrieving_agent

        result = run_retrieving_agent(
            db=self.app_repo.db,
            user=user,
            scheme_id=scheme_id,
            reuse_existing_draft=reuse_existing_draft,
            storage=self.storage,
        )
        return _to_application_detail(result["application_obj"])

    def refresh_autofill(
        self,
        *,
        user: User,
        application_id: UUID,
    ) -> CitizenApplicationDetailResponse:
        """Pull latest DB-stored document extractions and Citizen Profile via RetrievingAgent."""
        from app.agents.document_autofill import run_retrieving_agent

        app_obj = self._require_owned_application(user, application_id)
        if app_obj.status == ApplicationStatusEnum.CONFIRMED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Confirmed applications cannot be overwritten. Save as draft or start a new preparation draft.",
            )

        result = run_retrieving_agent(
            db=self.app_repo.db,
            user=user,
            scheme_id=app_obj.scheme_id,
            application_id=app_obj.id,
            reuse_existing_draft=True,
            storage=self.storage,
        )
        return _to_application_detail(result["application_obj"])

    def _merge_citizen_edits(
        self,
        *,
        app_obj: CitizenApplication,
        submitted_values: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        now_iso = datetime.now(timezone.utc).isoformat()
        allowed_keys = {f.field_key for f in app_obj.form.fields}
        field_values = dict(app_obj.field_values or {})
        field_sources = dict(app_obj.field_sources or {})

        for key, new_val in submitted_values.items():
            if key not in allowed_keys:
                continue
            prev_val = field_values.get(key)
            prev_meta = dict(field_sources.get(key) or {})
            prev_source = prev_meta.get("source", FieldProvenanceSourceEnum.EMPTY.value)
            orig_autofill = prev_meta.get("original_autofill_value")

            field_values[key] = new_val

            is_empty_now = new_val is None or (isinstance(new_val, str) and not new_val.strip())
            if is_empty_now and new_val is not False:
                new_source = FieldProvenanceSourceEnum.EMPTY.value
            elif new_val != prev_val:
                if prev_source in {
                    FieldProvenanceSourceEnum.CITIZEN_PROFILE.value,
                    FieldProvenanceSourceEnum.EDITED_FROM_PROFILE.value,
                }:
                    new_source = (
                        FieldProvenanceSourceEnum.CITIZEN_PROFILE.value
                        if new_val == orig_autofill
                        else FieldProvenanceSourceEnum.EDITED_FROM_PROFILE.value
                    )
                elif prev_source in {
                    FieldProvenanceSourceEnum.CONFIRMED_OCR.value,
                    FieldProvenanceSourceEnum.EDITED_FROM_OCR.value,
                }:
                    new_source = (
                        FieldProvenanceSourceEnum.CONFIRMED_OCR.value
                        if new_val == orig_autofill
                        else FieldProvenanceSourceEnum.EDITED_FROM_OCR.value
                    )
                else:
                    new_source = FieldProvenanceSourceEnum.MANUAL.value
            else:
                new_source = prev_source

            field_sources[key] = {
                **prev_meta,
                "source": new_source,
                "source_label": get_source_label(new_source),
                "updated_at": now_iso,
            }

        return field_values, field_sources

    def save_draft(
        self,
        *,
        user: User,
        application_id: UUID,
        field_values: dict[str, Any],
        save_as_status: str | None = None,
    ) -> CitizenApplicationDetailResponse:
        app_obj = self._require_owned_application(user, application_id)
        merged_vals, merged_sources = self._merge_citizen_edits(
            app_obj=app_obj,
            submitted_values=field_values,
        )
        normalized_vals, val_summary, auto_status = validate_application_fields(
            app_obj.form.fields,
            merged_vals,
        )

        # Explicitly preserve or transition only non-submission preparation statuses
        next_status = save_as_status or auto_status
        if next_status == ApplicationStatusEnum.READY_FOR_REVIEW.value and not val_summary["is_valid"]:
            next_status = ApplicationStatusEnum.IN_PROGRESS.value

        app_obj.field_values = normalized_vals
        app_obj.field_sources = merged_sources
        app_obj.validation_summary = val_summary
        app_obj.completion_percentage = val_summary["completion_percentage"]
        app_obj.status = next_status
        app_obj.citizen_acknowledged = False
        app_obj.confirmed_at = None

        saved = self.app_repo.save_application(app_obj)
        logger.info("Application draft saved: app_id=%s status=%s", saved.id, saved.status)
        return _to_application_detail(saved)

    def confirm_application(
        self,
        *,
        user: User,
        application_id: UUID,
        field_values: dict[str, Any] | None = None,
        acknowledge_responsibility: bool = True,
    ) -> CitizenApplicationDetailResponse:
        if not acknowledge_responsibility:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Please acknowledge your responsibility for verifying all details before confirming.",
            )

        app_obj = self._require_owned_application(user, application_id)
        if field_values is not None:
            merged_vals, merged_sources = self._merge_citizen_edits(
                app_obj=app_obj,
                submitted_values=field_values,
            )
        else:
            merged_vals = dict(app_obj.field_values or {})
            merged_sources = dict(app_obj.field_sources or {})

        normalized_vals, val_summary, _ = validate_application_fields(
            app_obj.form.fields,
            merged_vals,
        )
        if not val_summary["is_valid"]:
            missing_names = [m["field_label"] for m in val_summary["missing_required_fields"]]
            err_msgs = list(val_summary["field_errors"].values())
            detail_parts = []
            if missing_names:
                detail_parts.append("Missing required fields: " + ", ".join(missing_names))
            if err_msgs:
                detail_parts.append("Validation issues: " + "; ".join(err_msgs))
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=" | ".join(detail_parts) or "Application contains incomplete or invalid fields.",
            )

        app_obj.field_values = normalized_vals
        app_obj.field_sources = merged_sources
        app_obj.validation_summary = val_summary
        app_obj.completion_percentage = 100
        app_obj.status = ApplicationStatusEnum.CONFIRMED.value
        app_obj.citizen_acknowledged = True
        app_obj.confirmed_at = datetime.now(timezone.utc)

        saved = self.app_repo.save_application(app_obj)
        logger.info("Application confirmed for Module 8 readiness: app_id=%s", saved.id)
        return _to_application_detail(saved)

    def get_application(self, *, user: User, application_id: UUID) -> CitizenApplicationDetailResponse:
        app_obj = self._require_owned_application(user, application_id)
        return _to_application_detail(app_obj)

    def list_my_applications(self, *, user: User) -> CitizenApplicationListResponse:
        apps = self.app_repo.list_applications_by_user(user.id)
        return CitizenApplicationListResponse(
            items=[_to_application_summary(a) for a in apps],
            total=len(apps),
        )

    def delete_application(self, *, user: User, application_id: UUID) -> None:
        app_obj = self._require_owned_application(user, application_id)
        self.app_repo.delete_application(app_obj)

    def get_application_preview(
        self,
        *,
        user: User,
        application_id: UUID,
    ) -> ApplicationPreviewResponse:
        app_obj = self._require_owned_application(user, application_id)
        normalized_vals, val_summary, _ = validate_application_fields(
            app_obj.form.fields,
            app_obj.field_values or {},
        )
        field_sources = app_obj.field_sources or {}
        missing_keys = {m["field_key"] for m in val_summary["missing_required_fields"]}
        field_errors = val_summary["field_errors"]

        section_map: dict[str, PreviewSectionGroup] = {}
        for sec in app_obj.form.sections or []:
            section_map[sec["key"]] = PreviewSectionGroup(
                section_key=sec["key"],
                section_title=sec["title"],
                fields=[],
            )

        for field in app_obj.form.fields or []:
            sec_key = field.section_key
            if sec_key not in section_map:
                section_map[sec_key] = PreviewSectionGroup(
                    section_key=sec_key,
                    section_title=sec_key.replace("_", " ").title(),
                    fields=[],
                )
            src_meta = field_sources.get(field.field_key, {})
            src_code = src_meta.get("source", FieldProvenanceSourceEnum.EMPTY.value)
            section_map[sec_key].fields.append(
                PreviewFieldItem(
                    field_key=field.field_key,
                    field_label=field.field_label,
                    field_type=field.field_type,
                    is_required=field.is_required,
                    value=normalized_vals.get(field.field_key),
                    source=src_code,
                    source_label=get_source_label(src_code),
                    validation_error=field_errors.get(field.field_key),
                    is_missing_required=field.field_key in missing_keys,
                )
            )

        # Pull Module 5 document checklist summary safely (read-only)
        doc_refs: list[PreviewDocumentReference] = []
        try:
            checklist = DocumentRequirementService(
                self.scheme_repo,
                self.doc_req_repo,
                self.doc_repo,
            ).get_scheme_checklist(user=user, scheme_id=app_obj.scheme_id)
            for item in [*checklist.mandatory_documents, *checklist.optional_documents]:
                doc_refs.append(
                    PreviewDocumentReference(
                        requirement_name=item.requirement.document_name,
                        is_mandatory=item.requirement.is_mandatory,
                        status=item.status,
                        matched_document_title=item.matched_document_title,
                    )
                )
        except Exception as exc:
            logger.warning("Could not load checklist for preview app_id=%s: %s", app_obj.id, exc)

        return ApplicationPreviewResponse(
            application_id=app_obj.id,
            scheme_id=app_obj.scheme_id,
            scheme_name=app_obj.scheme.scheme_name if app_obj.scheme else "Government Scheme",
            department=app_obj.scheme.department if app_obj.scheme else "",
            official_url=app_obj.scheme.official_url if app_obj.scheme else None,
            status=app_obj.status,
            citizen_name=user.full_name,
            citizen_email=user.email,
            completion_percentage=val_summary["completion_percentage"],
            is_ready_to_confirm=val_summary["is_valid"],
            sections=list(section_map.values()),
            missing_required_fields=val_summary["missing_required_fields"],
            field_errors=field_errors,
            document_references=doc_refs,
            citizen_acknowledged=app_obj.citizen_acknowledged,
            confirmed_at=app_obj.confirmed_at,
            disclaimer=APPLICATION_PREPARATION_DISCLAIMER,
        )
