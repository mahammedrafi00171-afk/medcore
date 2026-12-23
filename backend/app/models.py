"""SQLAlchemy ORM models mapping to healthcare_db tables."""

from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    """Hospital staff, doctors, and administrator accounts."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), nullable=False, unique=True)
    email = Column(String(255), nullable=False, unique=True)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="staff", index=True)
    department = Column(String(100), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    created_patients = relationship("Patient", back_populates="created_by")


class Patient(Base):
    """Digital patient profile stored in healthcare_db.patients."""

    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(String(20), nullable=False, unique=True)
    full_name = Column(String(150), nullable=False, index=True)
    date_of_birth = Column(Date, nullable=False, index=True)
    age = Column(Integer, nullable=False)
    gender = Column(String(32), nullable=False)
    mobile_number = Column(String(20), nullable=False, index=True)
    email = Column(String(255), nullable=False, index=True)
    address = Column(Text, nullable=False)
    emergency_contact = Column(String(150), nullable=False)
    blood_group = Column(String(8), nullable=True)
    registration_date = Column(Date, nullable=False, index=True)
    registration_status = Column(String(32), nullable=False, default="Active", index=True)
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    created_by = relationship("User", back_populates="created_patients")
    duplicate_matches = relationship(
        "DuplicateReviewLog",
        foreign_keys="DuplicateReviewLog.matched_patient_id",
        back_populates="matched_patient",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("idx_patients_name_dob", "full_name", "date_of_birth"),
    )


class DuplicateReviewLog(Base):
    """Audit and review decisions for suspected duplicate patient registrations."""

    __tablename__ = "duplicate_review_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_name = Column(String(150), nullable=False)
    candidate_dob = Column(Date, nullable=False)
    candidate_mobile = Column(String(20), nullable=False)
    candidate_email = Column(String(255), nullable=False)
    matched_patient_id = Column(
        Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_patient_id = Column(
        Integer, ForeignKey("patients.id", ondelete="SET NULL"), nullable=True
    )
    similarity_score = Column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    match_reasons = Column(Text, nullable=False)
    decision = Column(String(32), nullable=False, default="pending", index=True)
    reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now, index=True)

    matched_patient = relationship(
        "Patient",
        foreign_keys=[matched_patient_id],
        back_populates="duplicate_matches",
    )
    created_patient = relationship("Patient", foreign_keys=[created_patient_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])


class RegistrationLog(Base):
    """Non-PII operational audit log for registration and verification events."""

    __tablename__ = "registration_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="SET NULL"), nullable=True)
    patient_code = Column(String(20), nullable=True, index=True)
    action = Column(String(64), nullable=False, index=True)
    status = Column(String(32), nullable=False, default="success")
    performed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    details = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now, index=True)

    patient = relationship("Patient", foreign_keys=[patient_id])
    performed_by = relationship("User", foreign_keys=[performed_by_id])


class PatientIdSequence(Base):
    """Per-year sequence counter for atomic PAT-YYYY-NNNN generation."""

    __tablename__ = "patient_id_sequences"

    reg_year = Column(Integer, primary_key=True)
    last_sequence = Column(Integer, nullable=False, default=0)
