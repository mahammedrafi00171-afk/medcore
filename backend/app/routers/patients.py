"""Patient registration, search, digital profile, and update endpoints."""

from datetime import date
from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_roles
from app.database import get_db
from app.models import DuplicateReviewLog, Patient, User
from app.schemas import (
    PatientCreate,
    PatientListResponse,
    PatientOut,
    PatientRegistrationResult,
    PatientUpdate,
    calculate_age,
)
from app.services.audit_service import record_registration_event
from app.services.duplicate_detection_service import check_potential_duplicates
from app.services.patient_id_service import generate_next_patient_id

router = APIRouter(prefix="/api/patients", tags=["Patients"])


def _find_patient_or_404(db: Session, patient_ref: str) -> Patient:
    """Lookup patient by numeric primary key or PAT-YYYY-NNNN identifier."""
    patient = None
    if patient_ref.isdigit():
        patient = db.query(Patient).filter(Patient.id == int(patient_ref)).first()
    if patient is None:
        patient = db.query(Patient).filter(Patient.patient_id == patient_ref.strip().upper()).first()
    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient record not found.",
        )
    return patient


@router.get("", response_model=PatientListResponse)
def list_patients(
    q: Optional[str] = Query(default=None, max_length=150),
    gender: Optional[str] = Query(default=None, max_length=32),
    blood_group: Optional[str] = Query(default=None, max_length=8),
    registration_status: Optional[str] = Query(default=None, max_length=32),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Search, filter, and paginate digital patient profiles."""
    query = db.query(Patient)

    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Patient.patient_id.ilike(term),
                Patient.full_name.ilike(term),
                Patient.mobile_number.ilike(term),
                Patient.email.ilike(term),
            )
        )
    if gender and gender.strip():
        query = query.filter(Patient.gender == gender.strip())
    if blood_group and blood_group.strip():
        query = query.filter(Patient.blood_group == blood_group.strip().upper())
    if registration_status and registration_status.strip():
        query = query.filter(Patient.registration_status == registration_status.strip())
    if date_from:
        query = query.filter(Patient.registration_date >= date_from)
    if date_to:
        query = query.filter(Patient.registration_date <= date_to)

    total = query.count()
    items = (
        query.order_by(Patient.created_at.desc(), Patient.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PatientListResponse(
        items=[PatientOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=PatientRegistrationResult, status_code=status.HTTP_201_CREATED)
def register_patient(
    payload: PatientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    """
    Validate patient registration details, run fuzzy duplicate detection,
    and either flag for staff review or generate a unique Patient ID and save.
    """
    if not payload.force_create_after_review:
        dup_check = check_potential_duplicates(
            db,
            full_name=payload.full_name,
            date_of_birth=payload.date_of_birth,
            mobile_number=payload.mobile_number,
            email=str(payload.email),
        )
        if dup_check.has_potential_duplicates:
            top_match = dup_check.matches[0]
            # Log pending duplicate review for top matches without creating/merging records
            for match in dup_check.matches[:3]:
                db.add(
                    DuplicateReviewLog(
                        candidate_name=payload.full_name,
                        candidate_dob=payload.date_of_birth,
                        candidate_mobile=payload.mobile_number,
                        candidate_email=str(payload.email).lower(),
                        matched_patient_id=match.matched_patient.id,
                        similarity_score=Decimal(str(match.similarity_score)),
                        match_reasons="; ".join(match.match_reasons),
                        decision="pending",
                    )
                )
            record_registration_event(
                db,
                action="duplicate_flagged",
                status="flagged",
                performed_by_id=current_user.id,
                details=(
                    f"Potential duplicate detected ({len(dup_check.matches)} match(es), "
                    f"top_score={top_match.similarity_score}%)"
                ),
            )
            db.commit()
            return PatientRegistrationResult(
                status="duplicate_review_required",
                message=(
                    f"Potential duplicate record(s) found (highest match: {top_match.similarity_score}%). "
                    "Authorized staff review is required before creating a new patient ID."
                ),
                duplicate_check=dup_check,
            )

    reg_date = payload.registration_date or date.today()
    computed_age = calculate_age(payload.date_of_birth, reg_date)
    patient_code = generate_next_patient_id(db, reg_date)

    patient = Patient(
        patient_id=patient_code,
        full_name=payload.full_name,
        date_of_birth=payload.date_of_birth,
        age=computed_age,
        gender=payload.gender,
        mobile_number=payload.mobile_number,
        email=str(payload.email).lower(),
        address=payload.address,
        emergency_contact=payload.emergency_contact,
        blood_group=payload.blood_group,
        registration_date=reg_date,
        registration_status=payload.registration_status,
        created_by_id=current_user.id,
    )
    db.add(patient)
    db.flush()

    action_name = "ai_assisted_registration" if payload.ai_assisted else "registered"
    record_registration_event(
        db,
        patient_id=patient.id,
        patient_code=patient.patient_id,
        action=action_name,
        status="success",
        performed_by_id=current_user.id,
        details=f"New patient registered via {'AI assistant' if payload.ai_assisted else 'registration form'}",
    )
    db.commit()
    db.refresh(patient)

    return PatientRegistrationResult(
        status="registered",
        message=f"Patient successfully registered with unique ID {patient.patient_id}.",
        patient=PatientOut.model_validate(patient),
    )


@router.get("/{patient_ref}", response_model=PatientOut)
def get_patient(
    patient_ref: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Retrieve a single digital patient profile by ID or PAT-YYYY-NNNN code."""
    return _find_patient_or_404(db, patient_ref)


@router.put("/{patient_ref}", response_model=PatientOut)
def update_patient(
    patient_ref: str,
    payload: PatientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    """Update an existing patient profile and recalculate age if DOB changes."""
    patient = _find_patient_or_404(db, patient_ref)
    updates = payload.model_dump(exclude_unset=True)

    for field, value in updates.items():
        if field == "email" and value is not None:
            setattr(patient, field, str(value).lower())
        else:
            setattr(patient, field, value)

    if "date_of_birth" in updates and updates["date_of_birth"] is not None:
        patient.age = calculate_age(patient.date_of_birth)

    record_registration_event(
        db,
        patient_id=patient.id,
        patient_code=patient.patient_id,
        action="updated",
        status="success",
        performed_by_id=current_user.id,
        details=f"Updated profile fields: {', '.join(sorted(updates.keys()))}",
    )
    db.commit()
    db.refresh(patient)
    return patient


@router.patch("/{patient_ref}/deactivate", response_model=PatientOut)
def deactivate_patient(
    patient_ref: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    """Admin-only: mark a patient profile Inactive without deleting clinical history."""
    patient = _find_patient_or_404(db, patient_ref)
    patient.registration_status = "Inactive"
    record_registration_event(
        db,
        patient_id=patient.id,
        patient_code=patient.patient_id,
        action="deactivated",
        status="success",
        performed_by_id=current_user.id,
        details="Patient profile status changed to Inactive by admin",
    )
    db.commit()
    db.refresh(patient)
    return patient
