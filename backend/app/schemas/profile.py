import re
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.family import (
    FamilyListResponse,
    clean_optional_text,
    validate_birth_date,
    validate_non_negative_decimal,
)
from app.schemas.user import normalize_and_validate_mobile, validate_full_name

PINCODE_PATTERN = re.compile(r"^[1-9][0-9]{5}$")

INDIAN_STATES_AND_UTS: dict[str, str] = {
    s.lower(): s
    for s in [
        "Andhra Pradesh",
        "Arunachal Pradesh",
        "Assam",
        "Bihar",
        "Chhattisgarh",
        "Goa",
        "Gujarat",
        "Haryana",
        "Himachal Pradesh",
        "Jharkhand",
        "Karnataka",
        "Kerala",
        "Madhya Pradesh",
        "Maharashtra",
        "Manipur",
        "Meghalaya",
        "Mizoram",
        "Nagaland",
        "Odisha",
        "Punjab",
        "Rajasthan",
        "Sikkim",
        "Tamil Nadu",
        "Telangana",
        "Tripura",
        "Uttar Pradesh",
        "Uttarakhand",
        "West Bengal",
        "Andaman and Nicobar Islands",
        "Chandigarh",
        "Dadra and Nagar Haveli and Daman and Diu",
        "Delhi",
        "Jammu and Kashmir",
        "Ladakh",
        "Lakshadweep",
        "Puducherry",
    ]
}


class GenderEnum(str, Enum):
    MALE = "male"
    FEMALE = "female"
    NON_BINARY = "non_binary"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"
    OTHER = "other"


class MaritalStatusEnum(str, Enum):
    SINGLE = "single"
    MARRIED = "married"
    WIDOWED = "widowed"
    DIVORCED = "divorced"
    SEPARATED = "separated"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


class QualificationEnum(str, Enum):
    NO_FORMAL_EDUCATION = "no_formal_education"
    PRIMARY_EDUCATION = "primary_education"
    SECONDARY_EDUCATION = "secondary_education"
    INTERMEDIATE_HIGHER_SECONDARY = "intermediate_higher_secondary"
    DIPLOMA = "diploma"
    UNDERGRADUATE = "undergraduate"
    POSTGRADUATE = "postgraduate"
    DOCTORAL_DEGREE = "doctoral_degree"
    OTHER = "other"


class EducationStatusEnum(str, Enum):
    NOT_ENROLLED = "not_enrolled"
    CURRENTLY_ENROLLED = "currently_enrolled"
    COMPLETED = "completed"
    DISCONTINUED = "discontinued"


class OccupationCategoryEnum(str, Enum):
    STUDENT = "student"
    GOVERNMENT_EMPLOYEE = "government_employee"
    PRIVATE_EMPLOYEE = "private_employee"
    SELF_EMPLOYED = "self_employed"
    FARMER = "farmer"
    DAILY_WAGE_WORKER = "daily_wage_worker"
    BUSINESS_OWNER = "business_owner"
    UNEMPLOYED = "unemployed"
    HOMEMAKER = "homemaker"
    OTHER = "other"


class EmploymentStatusEnum(str, Enum):
    EMPLOYED_FULL_TIME = "employed_full_time"
    EMPLOYED_PART_TIME = "employed_part_time"
    SELF_EMPLOYED = "self_employed"
    UNEMPLOYED = "unemployed"
    STUDENT = "student"
    RETIRED = "retired"
    HOMEMAKER = "homemaker"
    SEASONAL_WORKER = "seasonal_worker"


class IncomeSourceEnum(str, Enum):
    SALARY = "salary"
    BUSINESS = "business"
    AGRICULTURE = "agriculture"
    DAILY_WAGES = "daily_wages"
    PENSION = "pension"
    SELF_EMPLOYMENT = "self_employment"
    NO_INCOME = "no_income"
    MULTIPLE_SOURCES = "multiple_sources"
    OTHER = "other"
    PREFER_NOT_TO_DISCLOSE = "prefer_not_to_disclose"


class IncomeCategoryEnum(str, Enum):
    BELOW_1_LAKH = "below_1_lakh"
    ONE_TO_3_LAKH = "1_to_3_lakh"
    THREE_TO_5_LAKH = "3_to_5_lakh"
    FIVE_TO_10_LAKH = "5_to_10_lakh"
    ABOVE_10_LAKH = "above_10_lakh"
    PREFER_NOT_TO_DISCLOSE = "prefer_not_to_disclose"


class IncomeDisclosureEnum(str, Enum):
    DISCLOSED = "disclosed"
    PARTIAL = "partial"
    PREFER_NOT_TO_DISCLOSE = "prefer_not_to_disclose"


def validate_indian_state(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    canonical = INDIAN_STATES_AND_UTS.get(cleaned.lower())
    if not canonical:
        raise ValueError("Please select a valid Indian state or union territory.")
    return canonical


def validate_district(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    if len(cleaned) < 2 or len(cleaned) > 100:
        raise ValueError("District name must be between 2 and 100 characters.")
    return cleaned


def validate_pincode(value: str) -> str:
    cleaned = value.strip()
    if not PINCODE_PATTERN.match(cleaned):
        raise ValueError("PIN code must be a valid 6-digit Indian postal code (cannot start with 0).")
    return cleaned


def validate_completion_year_bounds(
    completion_year: int | None,
    currently_studying: bool | None,
    education_status: EducationStatusEnum | None,
) -> None:
    if completion_year is None:
        return
    current_year = date.today().year
    is_studying = bool(currently_studying) or education_status == EducationStatusEnum.CURRENTLY_ENROLLED
    max_year = current_year + 8 if is_studying else current_year
    if completion_year < 1940 or completion_year > max_year:
        raise ValueError(
            f"Completion year must be between 1940 and {max_year}."
        )


class CitizenProfileBase(BaseModel):
    """Shared validation helpers across full and partial profile updates."""

    # Optional permitted account updates synced to users table (not duplicated in citizen_profiles)
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    mobile_number: str | None = Field(default=None, min_length=10, max_length=20)

    gender: GenderEnum | None = None
    marital_status: MaritalStatusEnum | None = None
    mandal: str | None = Field(default=None, max_length=100)
    village_or_city: str | None = Field(default=None, max_length=120)
    residential_address: str | None = Field(default=None, max_length=500)

    highest_qualification: QualificationEnum | None = None
    current_education_status: EducationStatusEnum | None = None
    course_name: str | None = Field(default=None, max_length=150)
    institution_name: str | None = Field(default=None, max_length=200)
    completion_year: int | None = None
    currently_studying: bool | None = None

    occupation_category: OccupationCategoryEnum | None = None
    occupation: str | None = Field(default=None, max_length=120)
    employment_status: EmploymentStatusEnum | None = None
    organization_name: str | None = Field(default=None, max_length=200)
    monthly_income: Decimal | None = None

    annual_personal_income: Decimal | None = None
    annual_family_income: Decimal | None = None
    income_source: IncomeSourceEnum | None = None
    income_category: IncomeCategoryEnum | None = None
    income_disclosure_status: IncomeDisclosureEnum | None = None

    @field_validator("full_name")
    @classmethod
    def check_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_full_name(value)

    @field_validator("mobile_number")
    @classmethod
    def check_mobile_number(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_and_validate_mobile(value)

    @field_validator("mandal")
    @classmethod
    def check_mandal(cls, value: str | None) -> str | None:
        return clean_optional_text(value, 100)

    @field_validator("village_or_city")
    @classmethod
    def check_village_or_city(cls, value: str | None) -> str | None:
        return clean_optional_text(value, 120)

    @field_validator("residential_address")
    @classmethod
    def check_address(cls, value: str | None) -> str | None:
        return clean_optional_text(value, 500)

    @field_validator("course_name")
    @classmethod
    def check_course_name(cls, value: str | None) -> str | None:
        return clean_optional_text(value, 150)

    @field_validator("institution_name")
    @classmethod
    def check_institution_name(cls, value: str | None) -> str | None:
        return clean_optional_text(value, 200)

    @field_validator("occupation")
    @classmethod
    def check_occupation(cls, value: str | None) -> str | None:
        return clean_optional_text(value, 120)

    @field_validator("organization_name")
    @classmethod
    def check_organization_name(cls, value: str | None) -> str | None:
        return clean_optional_text(value, 200)

    @field_validator("monthly_income")
    @classmethod
    def check_monthly_income(cls, value: Decimal | None) -> Decimal | None:
        return validate_non_negative_decimal(value, "Monthly income")

    @field_validator("annual_personal_income")
    @classmethod
    def check_personal_income(cls, value: Decimal | None) -> Decimal | None:
        return validate_non_negative_decimal(value, "Annual personal income")

    @field_validator("annual_family_income")
    @classmethod
    def check_family_income(cls, value: Decimal | None) -> Decimal | None:
        return validate_non_negative_decimal(value, "Annual family income")


class CitizenProfileCreateRequest(CitizenProfileBase):
    """Payload for creating or fully replacing a citizen profile."""

    date_of_birth: date
    state: str = Field(..., min_length=2, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    pincode: str = Field(..., min_length=6, max_length=6)
    income_disclosure_status: IncomeDisclosureEnum = IncomeDisclosureEnum.DISCLOSED

    @field_validator("date_of_birth")
    @classmethod
    def check_dob(cls, value: date) -> date:
        return validate_birth_date(value)

    @field_validator("state")
    @classmethod
    def check_state(cls, value: str) -> str:
        return validate_indian_state(value)

    @field_validator("district")
    @classmethod
    def check_district(cls, value: str) -> str:
        return validate_district(value)

    @field_validator("pincode")
    @classmethod
    def check_pincode(cls, value: str) -> str:
        return validate_pincode(value)

    @model_validator(mode="after")
    def validate_education_and_income(self) -> "CitizenProfileCreateRequest":
        validate_completion_year_bounds(
            self.completion_year,
            self.currently_studying,
            self.current_education_status,
        )
        if self.income_disclosure_status == IncomeDisclosureEnum.PREFER_NOT_TO_DISCLOSE:
            self.income_category = IncomeCategoryEnum.PREFER_NOT_TO_DISCLOSE
        return self


class CitizenProfilePatchRequest(CitizenProfileBase):
    """Payload for partial updates to an existing citizen profile."""

    date_of_birth: date | None = None
    state: str | None = Field(default=None, min_length=2, max_length=100)
    district: str | None = Field(default=None, min_length=2, max_length=100)
    pincode: str | None = Field(default=None, min_length=6, max_length=6)

    @field_validator("date_of_birth")
    @classmethod
    def check_dob(cls, value: date | None) -> date | None:
        if value is None:
            return None
        return validate_birth_date(value)

    @field_validator("state")
    @classmethod
    def check_state(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_indian_state(value)

    @field_validator("district")
    @classmethod
    def check_district(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_district(value)

    @field_validator("pincode")
    @classmethod
    def check_pincode(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_pincode(value)

    @model_validator(mode="after")
    def validate_education_and_income(self) -> "CitizenProfilePatchRequest":
        validate_completion_year_bounds(
            self.completion_year,
            self.currently_studying,
            self.current_education_status,
        )
        if self.income_disclosure_status == IncomeDisclosureEnum.PREFER_NOT_TO_DISCLOSE:
            self.income_category = IncomeCategoryEnum.PREFER_NOT_TO_DISCLOSE
        return self


class PersonalInfoOutput(BaseModel):
    full_name: str
    email: str
    mobile_number: str
    email_verified: bool
    profile_verified: bool
    date_of_birth: date
    age: int
    gender: str | None
    marital_status: str | None
    preferred_language: str


class LocationInfoOutput(BaseModel):
    state: str
    district: str
    mandal: str | None
    village_or_city: str | None
    pincode: str
    residential_address: str | None


class EducationInfoOutput(BaseModel):
    highest_qualification: str | None
    current_education_status: str | None
    course_name: str | None
    institution_name: str | None
    completion_year: int | None
    currently_studying: bool | None


class OccupationInfoOutput(BaseModel):
    occupation_category: str | None
    occupation: str | None
    employment_status: str | None
    organization_name: str | None
    monthly_income: Decimal | None


class IncomeInfoOutput(BaseModel):
    currency: str = "INR"
    annual_personal_income: Decimal | None
    annual_family_income: Decimal | None
    income_source: str | None
    income_category: str | None
    income_disclosure_status: str


class ProfileCompletionResponse(BaseModel):
    has_profile: bool
    percentage: int
    sections: dict[str, str]
    completed_sections: int
    total_applicable_sections: int


class CitizenProfileResponse(BaseModel):
    """Structured citizen profile output designed for Module 2 UI and Modules 3-7 AI agents."""

    id: UUID
    user_id: UUID
    personal: PersonalInfoOutput
    location: LocationInfoOutput
    education: EducationInfoOutput
    occupation: OccupationInfoOutput
    income: IncomeInfoOutput
    family: FamilyListResponse
    completion: ProfileCompletionResponse
    created_at: datetime
    updated_at: datetime
