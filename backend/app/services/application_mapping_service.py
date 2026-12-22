import re
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from app.models.citizen_profile import CitizenProfile
from app.models.document_extracted_data import DocumentExtractedData
from app.models.scheme_application_form_field import SchemeApplicationFormField
from app.models.user import User
from app.schemas.application import ApplicationStatusEnum, FieldProvenanceSourceEnum

SOURCE_LABELS: dict[str, str] = {
    FieldProvenanceSourceEnum.CITIZEN_PROFILE.value: "Citizen Profile",
    FieldProvenanceSourceEnum.CONFIRMED_OCR.value: "Confirmed OCR Information",
    FieldProvenanceSourceEnum.EDITED_FROM_PROFILE.value: "Edited by Citizen (originally Profile)",
    FieldProvenanceSourceEnum.EDITED_FROM_OCR.value: "Edited by Citizen (originally Confirmed OCR)",
    FieldProvenanceSourceEnum.MANUAL.value: "Entered Manually",
    FieldProvenanceSourceEnum.EMPTY.value: "Not Provided",
}


def get_source_label(source_code: str) -> str:
    return SOURCE_LABELS.get(source_code, "Not Provided")


def _normalize_scalar(val: Any) -> Any:
    if isinstance(val, Decimal):
        f = float(val)
        return int(f) if f.is_integer() else round(f, 2)
    if isinstance(val, date):
        return val.isoformat()
    return val


def resolve_profile_field(
    *,
    user: User,
    profile: CitizenProfile | None,
    mapping_key: str | None,
) -> Any:
    """Resolve an application field safely from Module 1 User + Module 2 CitizenProfile."""
    if not mapping_key:
        return None

    # Personal identity basics live on Module 1 User
    if mapping_key == "personal.full_name":
        return user.full_name or None
    if mapping_key == "personal.email":
        return user.email or None
    if mapping_key == "personal.mobile_number":
        return user.mobile_number or None

    if profile is None:
        return None

    profile_map: dict[str, Any] = {
        "personal.date_of_birth": profile.date_of_birth,
        "personal.gender": profile.gender,
        "personal.marital_status": profile.marital_status,
        "location.state": profile.state,
        "location.district": profile.district,
        "location.mandal": profile.mandal,
        "location.village_or_city": profile.village_or_city,
        "location.pincode": profile.pincode,
        "location.residential_address": profile.residential_address,
        "education.highest_qualification": profile.highest_qualification,
        "education.current_education_status": profile.current_education_status,
        "education.course_name": profile.course_name,
        "education.institution_name": profile.institution_name,
        "education.completion_year": profile.completion_year,
        "education.currently_studying": profile.currently_studying,
        "occupation.occupation_category": profile.occupation_category,
        "occupation.occupation": profile.occupation,
        "occupation.employment_status": profile.employment_status,
        "occupation.organization_name": profile.organization_name,
        "occupation.monthly_income": profile.monthly_income,
        "income.annual_personal_income": profile.annual_personal_income,
        "income.annual_family_income": profile.annual_family_income,
        "income.income_source": profile.income_source,
        "income.income_category": profile.income_category,
        "family.total_members": len(profile.family_members) if profile.family_members is not None else 0,
    }
    raw = profile_map.get(mapping_key)
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    if mapping_key == "family.total_members" and raw == 0:
        return None
    return _normalize_scalar(raw)


CROSS_DOCUMENT_IDENTITY_KEYS = {
    "citizen_name",
    "student_name",
    "address",
    "mandal",
    "district",
    "state",
    "pincode",
    "date_of_birth",
    "gender",
}

FALLBACK_FIELD_KEY_TO_OCR_KEY = {
    "applicant_name": "citizen_name",
    "date_of_birth": "date_of_birth",
    "gender": "gender",
    "mandal_or_taluk": "mandal",
    "pincode": "pincode",
}


def resolve_confirmed_ocr_field(
    *,
    confirmed_records: list[DocumentExtractedData],
    ocr_mapping_key: str | None,
    preferred_doc_type: str | None = None,
) -> tuple[Any, DocumentExtractedData | None]:
    """
    Resolve an application field strictly from confirmed uploaded document OCR records.
    Never treats unconfirmed OCR extraction or raw drafts as confirmed values.
    """
    if not ocr_mapping_key:
        return None, None

    lookup_keys = [ocr_mapping_key]
    if ocr_mapping_key == "student_name":
        lookup_keys.append("citizen_name")
    elif ocr_mapping_key == "citizen_name":
        lookup_keys.append("student_name")

    # Confirmed records are sorted newest-first; match preferred document_type first if specified
    ordered = list(confirmed_records)
    if preferred_doc_type:
        matching_type = [r for r in ordered if r.document_type == preferred_doc_type and r.is_confirmed]
        for rec in matching_type:
            for k in lookup_keys:
                val = (rec.confirmed_fields or {}).get(k)
                if val is not None and (not isinstance(val, str) or val.strip()):
                    return _normalize_scalar(val), rec
        # For document-specific values (e.g. certificate_number, annual_income, category),
        # do NOT cross-contaminate across document categories.
        if ocr_mapping_key not in CROSS_DOCUMENT_IDENTITY_KEYS:
            return None, None

    for rec in ordered:
        if not rec.is_confirmed or rec.confirmed_fields is None:
            continue
        for k in lookup_keys:
            val = rec.confirmed_fields.get(k)
            if val is not None and (not isinstance(val, str) or val.strip()):
                return _normalize_scalar(val), rec
    return None, None


def compute_autofill_for_form(
    *,
    user: User,
    profile: CitizenProfile | None,
    confirmed_records: list[DocumentExtractedData],
    form_fields: list[SchemeApplicationFormField],
    existing_values: dict[str, Any] | None = None,
    existing_sources: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    Populate form fields from Module 2 Profile + confirmed Module 6 OCR records.
    Preserves any values already manually edited by the citizen.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    values: dict[str, Any] = dict(existing_values or {})
    sources: dict[str, Any] = dict(existing_sources or {})

    manual_or_edited_sources = {
        FieldProvenanceSourceEnum.MANUAL.value,
        FieldProvenanceSourceEnum.EDITED_FROM_PROFILE.value,
        FieldProvenanceSourceEnum.EDITED_FROM_OCR.value,
    }

    for field in form_fields:
        key = field.field_key
        current_meta = dict(sources.get(key) or {})
        current_src = current_meta.get("source")
        current_val = values.get(key)

        # Preserve citizen-edited or manually entered values during auto-fill refresh
        if current_src in manual_or_edited_sources and current_val not in (None, ""):
            continue

        profile_val = resolve_profile_field(
            user=user,
            profile=profile,
            mapping_key=field.profile_mapping_key,
        )
        effective_ocr_key = field.ocr_mapping_key or FALLBACK_FIELD_KEY_TO_OCR_KEY.get(key)
        ocr_val, ocr_rec = resolve_confirmed_ocr_field(
            confirmed_records=confirmed_records,
            ocr_mapping_key=effective_ocr_key,
            preferred_doc_type=field.ocr_document_type,
        )

        # Prefer Confirmed OCR for certificate/income-certificate fields; otherwise prefer Profile when present
        prefer_ocr = bool(field.ocr_document_type == "income_certificate" or (field.ocr_mapping_key and not field.profile_mapping_key))
        chosen_val = None
        chosen_source = FieldProvenanceSourceEnum.EMPTY.value
        extra_meta: dict[str, Any] = {}

        if prefer_ocr and ocr_val is not None:
            chosen_val = ocr_val
            chosen_source = FieldProvenanceSourceEnum.CONFIRMED_OCR.value
            extra_meta = {
                "confirmed_ocr_job_id": str(ocr_rec.ocr_job_id),
                "document_id": str(ocr_rec.document_id),
            }
        elif profile_val is not None:
            chosen_val = profile_val
            chosen_source = FieldProvenanceSourceEnum.CITIZEN_PROFILE.value
        elif ocr_val is not None:
            chosen_val = ocr_val
            chosen_source = FieldProvenanceSourceEnum.CONFIRMED_OCR.value
            extra_meta = {
                "confirmed_ocr_job_id": str(ocr_rec.ocr_job_id),
                "document_id": str(ocr_rec.document_id),
            }

        # Ensure dropdown option compatibility if auto-filled value does not match option list cleanly
        if chosen_val is not None and field.field_type in {"dropdown", "radio"} and field.options:
            lower_opts = {str(opt).lower(): opt for opt in field.options}
            val_lower = str(chosen_val).strip().lower()
            if val_lower in lower_opts:
                chosen_val = lower_opts[val_lower]
            else:
                matched_alias = None
                if field.field_key == "highest_qualification":
                    if any(k in val_lower for k in ("b.tech", "btech", "b.e", "b.sc", "b.com", "b.a", "bachelor", "undergrad")):
                        matched_alias = lower_opts.get("undergraduate")
                    elif any(k in val_lower for k in ("m.tech", "mtech", "m.sc", "mba", "mca", "master", "postgrad")):
                        matched_alias = lower_opts.get("postgraduate")
                    elif "diploma" in val_lower or "iti" in val_lower:
                        matched_alias = lower_opts.get("diploma")
                    elif any(k in val_lower for k in ("inter", "12th", "ssc", "10th", "secondary")):
                        matched_alias = lower_opts.get("intermediate_higher_secondary")
                if matched_alias is not None:
                    chosen_val = matched_alias
                else:
                    # Leave blank if taxonomy differs rather than guessing an unverified dropdown option
                    chosen_val = None
                    chosen_source = FieldProvenanceSourceEnum.EMPTY.value
                    extra_meta = {}

        if chosen_val is not None:
            values[key] = chosen_val
            sources[key] = {
                "source": chosen_source,
                "source_label": get_source_label(chosen_source),
                "original_autofill_value": chosen_val,
                "updated_at": now_iso,
                **extra_meta,
            }
        else:
            if key not in values:
                values[key] = False if field.field_type == "checkbox" else None
            sources[key] = {
                "source": FieldProvenanceSourceEnum.EMPTY.value,
                "source_label": get_source_label(FieldProvenanceSourceEnum.EMPTY.value),
                "original_autofill_value": None,
                "updated_at": now_iso,
            }

    return values, sources


def _is_field_populated(field: SchemeApplicationFormField, value: Any) -> bool:
    if field.field_type == "checkbox":
        return value is True
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def validate_application_fields(
    form_fields: list[SchemeApplicationFormField],
    field_values: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], str]:
    """
    Normalize, validate formats/rules, detect missing required fields, and compute completion %.
    Returns (normalized_values, validation_summary, suggested_status).
    """
    normalized: dict[str, Any] = {}
    field_errors: dict[str, str] = {}
    missing_required: list[dict[str, str]] = []
    completed_required = 0
    total_required = 0
    completed_total = 0

    for field in form_fields:
        key = field.field_key
        raw_val = field_values.get(key)
        rules = field.validation_rules or {}

        if field.field_type == "checkbox":
            val = bool(raw_val)
            normalized[key] = val
            if val:
                completed_total += 1
        elif raw_val is None or (isinstance(raw_val, str) and not raw_val.strip()):
            normalized[key] = None
        else:
            if field.field_type == "number":
                try:
                    num = float(str(raw_val).replace(",", "").strip())
                    parsed_num: int | float = int(num) if num.is_integer() else round(num, 2)
                    normalized[key] = parsed_num
                    if "min" in rules and parsed_num < rules["min"]:
                        field_errors[key] = f"{field.field_label} must be at least {rules['min']}."
                    elif "max" in rules and parsed_num > rules["max"]:
                        field_errors[key] = f"{field.field_label} must not exceed {rules['max']}."
                    completed_total += 1
                except ValueError:
                    normalized[key] = raw_val
                    field_errors[key] = f"{field.field_label} must be a valid number."
            elif field.field_type == "date":
                date_str = str(raw_val).strip()
                normalized[key] = date_str
                try:
                    parsed_d = date.fromisoformat(date_str)
                    if key == "date_of_birth" and parsed_d > date.today():
                        field_errors[key] = "Date of Birth cannot be in the future."
                except ValueError:
                    field_errors[key] = f"{field.field_label} must use YYYY-MM-DD format."
                completed_total += 1
            elif field.field_type in {"dropdown", "radio"}:
                text_val = str(raw_val).strip()
                normalized[key] = text_val
                if field.options and text_val not in [str(o) for o in field.options]:
                    field_errors[key] = f"Select a valid option for {field.field_label}."
                completed_total += 1
            else:
                text_val = " ".join(str(raw_val).strip().split())
                normalized[key] = text_val
                max_len = int(rules.get("max_length", 500))
                if len(text_val) > max_len:
                    field_errors[key] = f"{field.field_label} must not exceed {max_len} characters."
                elif "pattern" in rules and not re.fullmatch(rules["pattern"], text_val):
                    field_errors[key] = rules.get(
                        "pattern_message", f"{field.field_label} format is invalid."
                    )
                completed_total += 1

        populated = _is_field_populated(field, normalized.get(key))
        if field.is_required:
            total_required += 1
            if not populated:
                missing_required.append(
                    {
                        "field_key": key,
                        "field_label": field.field_label,
                        "section_key": field.section_key,
                    }
                )
            elif key not in field_errors:
                completed_required += 1

    total_fields = len(form_fields)
    if total_required > 0:
        completion_pct = round((completed_required / total_required) * 100)
    elif total_fields > 0:
        completion_pct = round((completed_total / total_fields) * 100)
    else:
        completion_pct = 100

    is_valid = len(missing_required) == 0 and len(field_errors) == 0

    if completed_total == 0:
        suggested_status = ApplicationStatusEnum.DRAFT.value
    elif is_valid:
        suggested_status = ApplicationStatusEnum.READY_FOR_REVIEW.value
    else:
        suggested_status = ApplicationStatusEnum.IN_PROGRESS.value

    summary = {
        "is_valid": is_valid,
        "missing_required_fields": missing_required,
        "field_errors": field_errors,
        "completion_percentage": completion_pct,
        "completed_required_count": completed_required,
        "total_required_count": total_required,
        "completed_total_count": completed_total,
        "total_fields_count": total_fields,
    }
    return normalized, summary, suggested_status
