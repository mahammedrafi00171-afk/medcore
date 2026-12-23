"""Concurrency-safe automatic Patient ID generation (PAT-YYYY-NNNN)."""

from datetime import date
import re
import threading
import time
from typing import Optional
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.models import Patient, PatientIdSequence

_seq_alloc_lock = threading.Lock()
_PID_PATTERN = re.compile(r"^PAT-(\d{4})-(\d+)$")


def _max_existing_sequence_for_year(db: Session, year: int) -> int:
    """Inspect existing patients for the given year to avoid collisions after manual seeding."""
    prefix = f"PAT-{year}-"
    existing_ids = (
        db.query(Patient.patient_id)
        .filter(Patient.patient_id.like(f"{prefix}%"))
        .all()
    )
    max_seq = 0
    for (pid,) in existing_ids:
        match = _PID_PATTERN.match(pid or "")
        if match and int(match.group(1)) == year:
            max_seq = max(max_seq, int(match.group(2)))
    return max_seq


def generate_next_patient_id(db: Session, registration_date: Optional[date] = None) -> str:
    """
    Generate the next unique PAT-YYYY-NNNN identifier safely under concurrent registrations.
    Uses an independent atomic sequence transaction with row-level locking (SELECT ... FOR UPDATE)
    on MySQL and serialized atomic commit on SQLite so concurrent callers never receive the same ID.
    """
    target_year = (registration_date or date.today()).year
    bind = db.get_bind()
    dialect_name = bind.dialect.name if bind is not None else "mysql"
    SeqSession = sessionmaker(autocommit=False, autoflush=False, bind=bind, future=True)

    def _allocate_atomically() -> str:
        with SeqSession() as seq_db:
            seq_row = (
                seq_db.query(PatientIdSequence)
                .filter(PatientIdSequence.reg_year == target_year)
                .with_for_update()
                .first()
            )
            if seq_row is None:
                initial_max = _max_existing_sequence_for_year(seq_db, target_year)
                try:
                    seq_db.add(PatientIdSequence(reg_year=target_year, last_sequence=initial_max))
                    seq_db.flush()
                except IntegrityError:
                    seq_db.rollback()
                seq_row = (
                    seq_db.query(PatientIdSequence)
                    .filter(PatientIdSequence.reg_year == target_year)
                    .with_for_update()
                    .one()
                )

            existing_max = _max_existing_sequence_for_year(seq_db, target_year)
            if seq_row.last_sequence < existing_max:
                seq_row.last_sequence = existing_max

            while True:
                seq_row.last_sequence += 1
                candidate_id = f"PAT-{target_year}-{seq_row.last_sequence:04d}"
                exists = (
                    seq_db.query(Patient.id)
                    .filter(Patient.patient_id == candidate_id)
                    .first()
                )
                if not exists:
                    seq_db.commit()
                    return candidate_id

    if dialect_name == "sqlite":
        with _seq_alloc_lock:
            for attempt in range(5):
                try:
                    return _allocate_atomically()
                except OperationalError:
                    time.sleep(0.05 * (attempt + 1))
            return _allocate_atomically()

    # MySQL / InnoDB path: row-level FOR UPDATE lock inside dedicated atomic transaction
    for attempt in range(5):
        try:
            with SeqSession() as ping_db:
                ping_db.execute(text("SELECT 1"))
            return _allocate_atomically()
        except (OperationalError, IntegrityError):
            if attempt == 4:
                raise
            time.sleep(0.05 * (attempt + 1))
    raise RuntimeError("Failed to allocate unique patient ID after retries.")
