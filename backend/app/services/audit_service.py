"""Non-PII operational audit logging service."""

import logging
from typing import Optional
from sqlalchemy.orm import Session

from app.models import RegistrationLog

logger = logging.getLogger("patient_registration.audit")


def record_registration_event(
    db: Session,
    *,
    action: str,
    status: str = "success",
    patient_id: Optional[int] = None,
    patient_code: Optional[str] = None,
    performed_by_id: Optional[int] = None,
    details: Optional[str] = None,
) -> RegistrationLog:
    """
    Persist a non-PII operational audit log record and emit a safe structured log.
    Never include sensitive PII (DOB, mobile, email, address, emergency phone) in details.
    """
    safe_details = (details or "")[:500]
    entry = RegistrationLog(
        patient_id=patient_id,
        patient_code=patient_code,
        action=action,
        status=status,
        performed_by_id=performed_by_id,
        details=safe_details,
    )
    db.add(entry)
    logger.info(
        "audit_event action=%s status=%s patient_code=%s actor_id=%s",
        action,
        status,
        patient_code or "N/A",
        performed_by_id or "system",
    )
    return entry
