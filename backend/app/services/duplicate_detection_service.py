"""Fuzzy duplicate patient detection service (never auto-merges or deletes)."""

from datetime import date
import re
from typing import Dict, List, Optional, Tuple
from rapidfuzz import fuzz
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Patient
from app.schemas import DuplicateCheckResponse, DuplicateMatchItem, PatientOut


def _norm_name(name: Optional[str]) -> str:
    if not name:
        return ""
    return re.sub(r"[^a-z\s]", " ", name.lower()).strip()


def _norm_phone_digits(phone: Optional[str]) -> str:
    if not phone:
        return ""
    digits = re.sub(r"\D", "", phone)
    return digits[-10:] if len(digits) >= 10 else digits


def _norm_email(email: Optional[str]) -> str:
    return (email or "").strip().lower()


def _score_name(a: str, b: str) -> float:
    na, nb = _norm_name(a), _norm_name(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 100.0
    token_sort = fuzz.token_sort_ratio(na, nb)
    w_ratio = fuzz.WRatio(na, nb)
    partial = fuzz.partial_ratio(na, nb)
    return round(max(token_sort, 0.7 * w_ratio + 0.3 * partial), 2)


def _score_dob(dob_a: Optional[date], dob_b: Optional[date]) -> Tuple[float, Optional[str]]:
    if not dob_a or not dob_b:
        return 0.0, None
    if dob_a == dob_b:
        return 100.0, "Exact date of birth match"
    # Detect day/month transposition (e.g. 1991-05-09 vs 1991-09-05)
    if dob_a.year == dob_b.year and dob_a.month == dob_b.day and dob_a.day == dob_b.month:
        return 85.0, "Possible day/month transposition in date of birth"
    if dob_a.year == dob_b.year and dob_a.month == dob_b.month:
        return 60.0, "Same birth year and month"
    if dob_a.year == dob_b.year:
        return 35.0, "Same birth year"
    return 0.0, None


def _score_mobile(mob_a: Optional[str], mob_b: Optional[str]) -> Tuple[float, Optional[str]]:
    da, db_digits = _norm_phone_digits(mob_a), _norm_phone_digits(mob_b)
    if not da or not db_digits:
        return 0.0, None
    if da == db_digits:
        return 100.0, "Exact mobile number match"
    ratio = fuzz.ratio(da, db_digits)
    if ratio >= 80:
        return round(ratio, 2), f"Near-identical mobile number ({int(ratio)}%)"
    return 0.0, None


def _score_email(email_a: Optional[str], email_b: Optional[str]) -> Tuple[float, Optional[str]]:
    ea, eb = _norm_email(email_a), _norm_email(email_b)
    if not ea or not eb:
        return 0.0, None
    if ea == eb:
        return 100.0, "Exact email address match"
    local_a, _, dom_a = ea.partition("@")
    local_b, _, dom_b = eb.partition("@")
    ratio = fuzz.ratio(ea, eb)
    local_ratio = fuzz.ratio(local_a, local_b)
    if local_a == local_b and local_a:
        return 82.0, "Matching email username across domains"
    if dom_a == dom_b and local_ratio >= 80:
        return round(local_ratio, 2), f"Similar email address ({int(local_ratio)}%)"
    if ratio >= 82:
        return round(ratio, 2), f"Similar email address ({int(ratio)}%)"
    return 0.0, None


def check_potential_duplicates(
    db: Session,
    *,
    full_name: str,
    date_of_birth: Optional[date] = None,
    mobile_number: Optional[str] = None,
    email: Optional[str] = None,
    exclude_patient_pk: Optional[int] = None,
) -> DuplicateCheckResponse:
    """
    Compare candidate registration attributes against existing patients using fuzzy matching.
    Returns ranked potential matches for human staff review; never merges or deletes records.
    """
    settings = get_settings()
    review_threshold = settings.duplicate_review_threshold
    high_threshold = settings.duplicate_high_risk_threshold

    query = db.query(Patient)
    if exclude_patient_pk is not None:
        query = query.filter(Patient.id != exclude_patient_pk)

    existing_patients = query.all()
    matches: List[DuplicateMatchItem] = []

    for patient in existing_patients:
        name_score = _score_name(full_name, patient.full_name)
        dob_score, dob_reason = _score_dob(date_of_birth, patient.date_of_birth)
        mobile_score, mobile_reason = _score_mobile(mobile_number, patient.mobile_number)
        email_score, email_reason = _score_email(email, patient.email)

        # Weighted composite score across available candidate fields
        weights = {"name": 0.35, "dob": 0.25, "mobile": 0.25, "email": 0.15}
        active_weight = weights["name"]
        weighted_sum = name_score * weights["name"]

        if date_of_birth is not None:
            active_weight += weights["dob"]
            weighted_sum += dob_score * weights["dob"]
        if mobile_number:
            active_weight += weights["mobile"]
            weighted_sum += mobile_score * weights["mobile"]
        if email:
            active_weight += weights["email"]
            weighted_sum += email_score * weights["email"]

        composite = (weighted_sum / active_weight) if active_weight > 0 else 0.0

        # Strong identifier escalation rules so critical identifier matches are always flagged
        if mobile_score == 100.0 and name_score >= 55.0:
            composite = max(composite, 86.0)
        elif email_score == 100.0 and name_score >= 55.0:
            composite = max(composite, 84.0)
        elif name_score >= 90.0 and dob_score == 100.0:
            composite = max(composite, 88.0)
        elif mobile_score == 100.0:
            composite = max(composite, 70.0)
        elif email_score == 100.0:
            composite = max(composite, 68.0)

        composite = round(min(100.0, composite), 2)

        if composite >= review_threshold:
            reasons: List[str] = []
            if name_score >= 95.0:
                reasons.append(f"Exact or near-exact name match ({int(name_score)}%)")
            elif name_score >= 75.0:
                reasons.append(f"Fuzzy name match ({int(name_score)}%)")
            if dob_reason:
                reasons.append(dob_reason)
            if mobile_reason:
                reasons.append(mobile_reason)
            if email_reason:
                reasons.append(email_reason)
            if not reasons:
                reasons.append(f"Combined profile similarity ({composite}%)")

            risk_level = (
                "High" if composite >= high_threshold else ("Medium" if composite >= 72.0 else "Low")
            )

            matches.append(
                DuplicateMatchItem(
                    matched_patient=PatientOut.model_validate(patient),
                    similarity_score=composite,
                    risk_level=risk_level,
                    field_scores={
                        "full_name": round(name_score, 2),
                        "date_of_birth": round(dob_score, 2),
                        "mobile_number": round(mobile_score, 2),
                        "email": round(email_score, 2),
                    },
                    match_reasons=reasons,
                )
            )

    matches.sort(key=lambda m: m.similarity_score, reverse=True)
    highest = matches[0].similarity_score if matches else 0.0

    return DuplicateCheckResponse(
        has_potential_duplicates=len(matches) > 0,
        highest_score=highest,
        matches=matches[:10],
    )
