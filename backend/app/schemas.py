"""Pydantic request/response schemas and strict field validators."""

from datetime import date, datetime, timedelta
import re
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


VALID_GENDERS = {
    "male": "Male",
    "m": "Male",
    "female": "Female",
    "f": "Female",
    "other": "Other",
    "prefer not to say": "Prefer not to say",
}

VALID_BLOOD_GROUPS = {"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}
VALID_STATUSES = {"Active", "Pending Review", "Verified", "Inactive"}
VALID_ROLES = {"admin", "staff", "doctor"}


def calculate_age(dob: date, ref_date: Optional[date] = None) -> int:
    """Compute exact age in completed years from date of birth."""
    today = ref_date or date.today()
    years = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    return max(0, years)


def normalize_mobile(raw: str) -> str:
    """Normalize phone number while preserving optional leading +."""
    cleaned = re.sub(r"[\s\-\(\)\.]+", "", raw.strip())
    if cleaned.startswith("+"):
        digits = "+" + re.sub(r"\D", "", cleaned[1:])
    else:
        digits = re.sub(r"\D", "", cleaned)
    return digits


# ---------------------------------------------------------------------------
# Auth & User Schemas
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    role: Literal["admin", "staff", "doctor"] = "staff"
    department: Optional[str] = Field(default="Patient Registration", max_length=100)

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        val = v.strip().lower()
        if not re.match(r"^[a-z0-9_.-]+$", val):
            raise ValueError("Username may only contain letters, numbers, dots, underscores, and hyphens.")
        return val


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    full_name: str
    role: str
    department: Optional[str] = None
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserOut


# ---------------------------------------------------------------------------
# Patient Schemas
# ---------------------------------------------------------------------------

class PatientBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    date_of_birth: date
    gender: str = Field(..., min_length=1, max_length=32)
    mobile_number: str = Field(..., min_length=7, max_length=25)
    email: EmailStr
    address: str = Field(..., min_length=5, max_length=500)
    emergency_contact: str = Field(..., min_length=5, max_length=150)
    blood_group: Optional[str] = Field(default=None, max_length=8)
    registration_date: Optional[date] = None
    registration_status: str = Field(default="Active", max_length=32)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        cleaned = re.sub(r"\s+", " ", v.strip())
        if len(cleaned) < 2 or not re.match(r"^[A-Za-z][A-Za-z\s\.\-\']+$", cleaned):
            raise ValueError("Full Name must contain valid alphabetic characters.")
        return cleaned

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob(cls, v: date) -> date:
        today = date.today()
        if v > today:
            raise ValueError("Date of Birth cannot be in the future.")
        if calculate_age(v, today) > 130:
            raise ValueError("Date of Birth indicates an unrealistic age over 130 years.")
        return v

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, v: str) -> str:
        normalized = VALID_GENDERS.get(v.strip().lower())
        if not normalized:
            raise ValueError("Gender must be one of: Male, Female, Other, Prefer not to say.")
        return normalized

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, v: str) -> str:
        norm = normalize_mobile(v)
        digit_count = len(norm.lstrip("+"))
        if digit_count < 10 or digit_count > 15:
            raise ValueError("Mobile Number must contain between 10 and 15 digits.")
        return norm

    @field_validator("address")
    @classmethod
    def validate_address(cls, v: str) -> str:
        cleaned = re.sub(r"\s+", " ", v.strip())
        if len(cleaned) < 5:
            raise ValueError("Address must be at least 5 characters.")
        return cleaned

    @field_validator("emergency_contact")
    @classmethod
    def validate_emergency_contact(cls, v: str) -> str:
        cleaned = re.sub(r"\s+", " ", v.strip())
        digits = re.sub(r"\D", "", cleaned)
        if len(digits) < 10:
            raise ValueError("Emergency Contact must include a valid 10+ digit phone number.")
        return cleaned

    @field_validator("blood_group")
    @classmethod
    def validate_blood_group(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        bg = v.strip().upper().replace(" ", "")
        if bg not in VALID_BLOOD_GROUPS:
            raise ValueError("Blood Group must be one of A+, A-, B+, B-, AB+, AB-, O+, O-.")
        return bg

    @field_validator("registration_status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in VALID_STATUSES:
            raise ValueError(f"Registration status must be one of: {', '.join(sorted(VALID_STATUSES))}.")
        return v

    @model_validator(mode="after")
    def set_default_reg_date(self) -> "PatientBase":
        if self.registration_date is None:
            self.registration_date = date.today()
        elif self.registration_date > date.today() + timedelta(days=1):
            raise ValueError("Registration Date cannot be in the distant future.")
        return self


class PatientCreate(PatientBase):
    """Payload to register a new patient (with optional duplicate review confirmation)."""

    force_create_after_review: bool = False
    review_notes: Optional[str] = Field(default=None, max_length=500)
    ai_assisted: bool = False


class PatientUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    mobile_number: Optional[str] = None
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
    blood_group: Optional[str] = None
    registration_status: Optional[str] = None

    @field_validator("full_name")
    @classmethod
    def val_name(cls, v: Optional[str]) -> Optional[str]:
        return PatientBase.validate_full_name(v) if v is not None else None

    @field_validator("date_of_birth")
    @classmethod
    def val_dob(cls, v: Optional[date]) -> Optional[date]:
        return PatientBase.validate_dob(v) if v is not None else None

    @field_validator("gender")
    @classmethod
    def val_gender(cls, v: Optional[str]) -> Optional[str]:
        return PatientBase.validate_gender(v) if v is not None else None

    @field_validator("mobile_number")
    @classmethod
    def val_mobile(cls, v: Optional[str]) -> Optional[str]:
        return PatientBase.validate_mobile(v) if v is not None else None

    @field_validator("address")
    @classmethod
    def val_address(cls, v: Optional[str]) -> Optional[str]:
        return PatientBase.validate_address(v) if v is not None else None

    @field_validator("emergency_contact")
    @classmethod
    def val_emergency(cls, v: Optional[str]) -> Optional[str]:
        return PatientBase.validate_emergency_contact(v) if v is not None else None

    @field_validator("blood_group")
    @classmethod
    def val_bg(cls, v: Optional[str]) -> Optional[str]:
        return PatientBase.validate_blood_group(v) if v is not None else None

    @field_validator("registration_status")
    @classmethod
    def val_status(cls, v: Optional[str]) -> Optional[str]:
        return PatientBase.validate_status(v) if v is not None else None


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: str
    full_name: str
    date_of_birth: date
    age: int
    gender: str
    mobile_number: str
    email: str
    address: str
    emergency_contact: str
    blood_group: Optional[str] = None
    registration_date: date
    registration_status: str
    created_at: datetime
    updated_at: datetime


class PatientListResponse(BaseModel):
    items: List[PatientOut]
    total: int
    page: int
    page_size: int


# ---------------------------------------------------------------------------
# Duplicate Detection & Review Schemas
# ---------------------------------------------------------------------------

class DuplicateCandidateIn(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=150)
    date_of_birth: Optional[date] = None
    mobile_number: Optional[str] = None
    email: Optional[str] = None


class DuplicateMatchItem(BaseModel):
    matched_patient: PatientOut
    similarity_score: float
    risk_level: Literal["High", "Medium", "Low"]
    field_scores: Dict[str, float]
    match_reasons: List[str]


class DuplicateCheckResponse(BaseModel):
    has_potential_duplicates: bool
    highest_score: float
    matches: List[DuplicateMatchItem]


class DuplicateReviewDecisionIn(BaseModel):
    decision: Literal["new_patient_confirmed", "existing_patient_confirmed"]
    matched_patient_id: int
    candidate_data: PatientCreate
    notes: Optional[str] = Field(default=None, max_length=500)


class DuplicateReviewLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_name: str
    candidate_dob: date
    candidate_mobile: str
    candidate_email: str
    matched_patient_id: int
    created_patient_id: Optional[int] = None
    similarity_score: float
    match_reasons: str
    decision: str
    reviewed_by_id: Optional[int] = None
    notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    matched_patient_code: Optional[str] = None
    matched_patient_name: Optional[str] = None


class PatientRegistrationResult(BaseModel):
    status: Literal["registered", "duplicate_review_required"]
    message: str
    patient: Optional[PatientOut] = None
    duplicate_check: Optional[DuplicateCheckResponse] = None


# ---------------------------------------------------------------------------
# AI Patient Information Assistant Schemas
# ---------------------------------------------------------------------------

class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = Field(default=None, max_length=64)
    current_draft: Dict[str, Any] = Field(default_factory=dict)
    confirm_requested: bool = False


class AIChatResponse(BaseModel):
    session_id: str
    reply: str
    extracted_fields: Dict[str, Any]
    newly_captured_fields: List[str]
    missing_required_fields: List[str]
    validation_errors: Dict[str, str]
    ready_for_confirmation: bool
    user_confirmed: bool
    completion_percentage: int


# ---------------------------------------------------------------------------
# Admin Dashboard & Audit Log Schemas
# ---------------------------------------------------------------------------

class DashboardStatsOut(BaseModel):
    total_patients: int
    todays_registrations: int
    new_patients_this_week: int
    possible_duplicate_records: int
    pending_duplicate_reviews: int
    verified_patients: int


class ChartSeriesPoint(BaseModel):
    label: str
    count: int


class DashboardChartsOut(BaseModel):
    daily_registrations: List[ChartSeriesPoint]
    gender_distribution: List[ChartSeriesPoint]
    blood_group_distribution: List[ChartSeriesPoint]
    status_distribution: List[ChartSeriesPoint]


class RegistrationLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: Optional[int] = None
    patient_code: Optional[str] = None
    action: str
    status: str
    performed_by_id: Optional[int] = None
    details: Optional[str] = None
    created_at: datetime
