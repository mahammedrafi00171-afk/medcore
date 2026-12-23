"""Hospital Admin Dashboard statistics, charts, and recent activity endpoints."""

from datetime import date, timedelta
from typing import Dict, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import DuplicateReviewLog, Patient, RegistrationLog, User
from app.schemas import (
    ChartSeriesPoint,
    DashboardChartsOut,
    DashboardStatsOut,
    PatientOut,
    RegistrationLogOut,
)

router = APIRouter(prefix="/api/dashboard", tags=["Admin Dashboard"])


@router.get("/stats", response_model=DashboardStatsOut)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return KPI counters for the hospital administration dashboard."""
    today = date.today()
    week_start = today - timedelta(days=6)

    total_patients = db.query(func.count(Patient.id)).scalar() or 0
    todays_registrations = (
        db.query(func.count(Patient.id))
        .filter(Patient.registration_date == today)
        .scalar()
        or 0
    )
    new_patients_this_week = (
        db.query(func.count(Patient.id))
        .filter(Patient.registration_date >= week_start)
        .scalar()
        or 0
    )
    possible_duplicate_records = (
        db.query(func.count(DuplicateReviewLog.id)).scalar() or 0
    )
    pending_duplicate_reviews = (
        db.query(func.count(DuplicateReviewLog.id))
        .filter(DuplicateReviewLog.decision == "pending")
        .scalar()
        or 0
    )
    verified_patients = (
        db.query(func.count(Patient.id))
        .filter(Patient.registration_status.in_(["Verified", "Active"]))
        .scalar()
        or 0
    )

    return DashboardStatsOut(
        total_patients=total_patients,
        todays_registrations=todays_registrations,
        new_patients_this_week=new_patients_this_week,
        possible_duplicate_records=possible_duplicate_records,
        pending_duplicate_reviews=pending_duplicate_reviews,
        verified_patients=verified_patients,
    )


@router.get("/charts", response_model=DashboardChartsOut)
def get_dashboard_charts(
    days: int = Query(default=7, ge=3, le=30),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return aggregated chart series for daily registrations and patient demographics."""
    today = date.today()
    start_date = today - timedelta(days=days - 1)

    daily_rows = (
        db.query(Patient.registration_date, func.count(Patient.id))
        .filter(Patient.registration_date >= start_date)
        .group_by(Patient.registration_date)
        .all()
    )
    daily_map: Dict[date, int] = {dt: cnt for dt, cnt in daily_rows}

    daily_registrations: List[ChartSeriesPoint] = []
    for offset in range(days):
        day_dt = start_date + timedelta(days=offset)
        daily_registrations.append(
            ChartSeriesPoint(label=day_dt.strftime("%b %d"), count=daily_map.get(day_dt, 0))
        )

    gender_rows = db.query(Patient.gender, func.count(Patient.id)).group_by(Patient.gender).all()
    gender_distribution = [ChartSeriesPoint(label=g or "Unknown", count=c) for g, c in gender_rows]

    bg_rows = (
        db.query(Patient.blood_group, func.count(Patient.id))
        .group_by(Patient.blood_group)
        .all()
    )
    blood_group_distribution = [
        ChartSeriesPoint(label=bg or "Unspecified", count=c) for bg, c in bg_rows
    ]

    status_rows = (
        db.query(Patient.registration_status, func.count(Patient.id))
        .group_by(Patient.registration_status)
        .all()
    )
    status_distribution = [ChartSeriesPoint(label=s, count=c) for s, c in status_rows]

    return DashboardChartsOut(
        daily_registrations=daily_registrations,
        gender_distribution=gender_distribution,
        blood_group_distribution=blood_group_distribution,
        status_distribution=status_distribution,
    )


@router.get("/recent")
def get_recent_activity(
    limit: int = Query(default=8, ge=1, le=50),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return recent registered patients and recent non-PII operational logs."""
    recent_patients = (
        db.query(Patient)
        .order_by(Patient.created_at.desc(), Patient.id.desc())
        .limit(limit)
        .all()
    )
    recent_logs = (
        db.query(RegistrationLog)
        .order_by(RegistrationLog.created_at.desc(), RegistrationLog.id.desc())
        .limit(limit)
        .all()
    )
    return {
        "recent_patients": [PatientOut.model_validate(p) for p in recent_patients],
        "recent_logs": [RegistrationLogOut.model_validate(l) for l in recent_logs],
    }
