"""Duplicate detection check and authorized staff review endpoints."""

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_roles
from app.database import get_db
from app.models import DuplicateReviewLog, Patient, User
from app.schemas import (
    DuplicateCandidateIn,
    DuplicateCheckResponse,
    DuplicateReviewDecisionIn,
    DuplicateReviewLogOut,
    PatientOut,
    PatientRegistrationResult,
    calculate_age,
)
from app.services.audit_service import record_registration_event
from app.services.duplicate_detection_service import check_potential_duplicates
from app.services.patient_id_service import generate_next_patient_id

router = APIRouter(prefix="/api/duplicates", tags=["Duplicate Detection"])


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@router.post("/check", response_model=DuplicateCheckResponse)
def preview_duplicate_check(
    payload: DuplicateCandidateIn,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Check existing records for fuzzy matches without creating or modifying data."""
    return check_potential_duplicates(
        db,
        full_name=payload.full_name,
        date_of_birth=payload.date_of_birth,
        mobile_number=payload.mobile_number,
        email=payload.email,
    )


@router.post("/review", response_model=PatientRegistrationResult)
def resolve_duplicate_review(
    payload: DuplicateReviewDecisionIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    """
    Record an authorized staff decision on a potential duplicate match.
    Never automatically merges or deletes existing patient records.
    """
    matched_patient = (
        db.query(Patient).filter(Patient.id == payload.matched_patient_id).first()
    )
    if not matched_patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Matched patient record not found.",
        )

    candidate = payload.candidate_data
    pending_logs = (
        db.query(DuplicateReviewLog)
        .filter(
            DuplicateReviewLog.matched_patient_id == matched_patient.id,
            DuplicateReviewLog.decision == "pending",
            DuplicateReviewLog.candidate_name == candidate.full_name,
        )
        .all()
    )

    if payload.decision == "existing_patient_confirmed":
        if pending_logs:
            for log_entry in pending_logs:
                log_entry.decision = "existing_patient_confirmed"
                log_entry.reviewed_by_id = current_user.id
                log_entry.notes = payload.notes or "Confirmed as existing registered patient"
                log_entry.reviewed_at = _utc_now()
        else:
            db.add(
                DuplicateReviewLog(
                    candidate_name=candidate.full_name,
                    candidate_dob=candidate.date_of_birth,
                    candidate_mobile=candidate.mobile_number,
                    candidate_email=str(candidate.email).lower(),
                    matched_patient_id=matched_patient.id,
                    similarity_score=Decimal("85.00"),
                    match_reasons="Staff confirmed candidate matches existing patient profile",
                    decision="existing_patient_confirmed",
                    reviewed_by_id=current_user.id,
                    notes=payload.notes or "Confirmed as existing registered patient",
                    reviewed_at=_utc_now(),
                )
            )

        record_registration_event(
            db,
            patient_id=matched_patient.id,
            patient_code=matched_patient.patient_id,
            action="duplicate_resolved",
            status="success",
            performed_by_id=current_user.id,
            details="Staff confirmed candidate belongs to existing patient; no duplicate created",
        )
        db.commit()
        return PatientRegistrationResult(
            status="registered",
            message=(
                f"Confirmed as existing patient ({matched_patient.patient_id}). "
                "Existing record preserved without merging or creating a duplicate."
            ),
            patient=PatientOut.model_validate(matched_patient),
        )

    # decision == "new_patient_confirmed" -> allocate new unique PAT-YYYY-NNNN
    reg_date = candidate.registration_date or date.today()
    patient_code = generate_next_patient_id(db, reg_date)
    new_patient = Patient(
        patient_id=patient_code,
        full_name=candidate.full_name,
        date_of_birth=candidate.date_of_birth,
        age=calculate_age(candidate.date_of_birth, reg_date),
        gender=candidate.gender,
        mobile_number=candidate.mobile_number,
        email=str(candidate.email).lower(),
        address=candidate.address,
        emergency_contact=candidate.emergency_contact,
        blood_group=candidate.blood_group,
        registration_date=reg_date,
        registration_status=candidate.registration_status,
        created_by_id=current_user.id,
    )
    db.add(new_patient)
    db.flush()

    if pending_logs:
        for log_entry in pending_logs:
            log_entry.decision = "new_patient_confirmed"
            log_entry.created_patient_id = new_patient.id
            log_entry.reviewed_by_id = current_user.id
            log_entry.notes = payload.notes or "Staff verified patient as a distinct new individual"
            log_entry.reviewed_at = _utc_now()
    else:
        db.add(
            DuplicateReviewLog(
                candidate_name=candidate.full_name,
                candidate_dob=candidate.date_of_birth,
                candidate_mobile=candidate.mobile_number,
                candidate_email=str(candidate.email).lower(),
                matched_patient_id=matched_patient.id,
                created_patient_id=new_patient.id,
                similarity_score=Decimal("75.00"),
                match_reasons="Staff reviewed potential match and confirmed distinct new patient",
                decision="new_patient_confirmed",
                reviewed_by_id=current_user.id,
                notes=payload.notes or "Confirmed new patient after duplicate review",
                reviewed_at=_utc_now(),
            )
        )

    record_registration_event(
        db,
        patient_id=new_patient.id,
        patient_code=new_patient.patient_id,
        action="duplicate_resolved",
        status="success",
        performed_by_id=current_user.id,
        details="Staff confirmed distinct new patient after duplicate review; new Patient ID issued",
    )
    db.commit()
    db.refresh(new_patient)

    return PatientRegistrationResult(
        status="registered",
        message=f"Confirmed as new patient and registered with unique ID {new_patient.patient_id}.",
        patient=PatientOut.model_validate(new_patient),
    )


@router.get("/logs", response_model=List[DuplicateReviewLogOut])
def list_duplicate_logs(
    decision: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Retrieve duplicate review log entries for hospital staff oversight."""
    query = db.query(DuplicateReviewLog)
    if decision:
        query = query.filter(DuplicateReviewLog.decision == decision)
    logs = query.order_by(DuplicateReviewLog.created_at.desc(), DuplicateReviewLog.id.desc()).limit(limit).all()

    results: List[DuplicateReviewLogOut] = []
    for entry in logs:
        out = DuplicateReviewLogOut(
            id=entry.id,
            candidate_name=entry.candidate_name,
            candidate_dob=entry.candidate_dob,
            candidate_mobile=entry.candidate_mobile,
            candidate_email=entry.candidate_email,
            matched_patient_id=entry.matched_patient_id,
            created_patient_id=entry.created_patient_id,
            similarity_score=float(entry.similarity_score),
            match_reasons=entry.match_reasons,
            decision=entry.decision,
            reviewed_by_id=entry.reviewed_by_id,
            notes=entry.notes,
            reviewed_at=entry.reviewed_at,
            created_at=entry.created_at,
            matched_patient_code=entry.matched_patient.patient_id if entry.matched_patient else None,
            matched_patient_name=entry.matched_patient.full_name if entry.matched_patient else None,
        )
        results.append(out)
    return results
