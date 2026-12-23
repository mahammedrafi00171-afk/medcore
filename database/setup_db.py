"""Database setup and fictional sample data seeder for MySQL (healthcare_db) or SQLite demo."""

from datetime import date, timedelta
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import text  # noqa: E402
from app.auth import hash_password  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import (  # noqa: E402
    DuplicateReviewLog,
    Patient,
    PatientIdSequence,
    RegistrationLog,
    User,
)
from app.schemas import calculate_age  # noqa: E402


def create_mysql_database_if_needed() -> None:
    """Ensure the MySQL healthcare_db schema exists before creating tables."""
    settings = get_settings()
    if not settings.database_url.startswith("mysql"):
        return

    import pymysql

    conn = pymysql.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{settings.mysql_database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()


def seed_initial_data(db) -> None:
    """Populate fictional staff accounts, sample patients, and audit logs if empty."""
    staff_specs = [
        ("admin", "admin@medcore-hospital.example", "Dr. Kavita Rao", "Admin@1234", "admin", "Hospital Administration"),
        ("registrar", "registrar@medcore-hospital.example", "Arjun Nair", "Staff@1234", "staff", "Front Desk Registration"),
        ("dr.mehta", "mehta@medcore-hospital.example", "Dr. Rohan Mehta", "Doctor@1234", "doctor", "Internal Medicine"),
    ]

    users_by_name = {}
    for username, email, full_name, raw_pwd, role, dept in staff_specs:
        existing = db.query(User).filter(User.username == username).first()
        if not existing:
            existing = User(
                username=username,
                email=email,
                full_name=full_name,
                hashed_password=hash_password(raw_pwd),
                role=role,
                department=dept,
                is_active=True,
            )
            db.add(existing)
            db.flush()
        users_by_name[username] = existing

    if db.query(Patient).count() == 0:
        today = date.today()
        year = today.year
        registrar_id = users_by_name["registrar"].id
        admin_id = users_by_name["admin"].id

        fictional_patients = [
            ("PAT-{year}-0001", "Aarav Sharma", date(1991, 5, 14), "Male", "+919876543210", "aarav.sharma@example.com",
             "142 Indiranagar 100ft Road, Bengaluru, Karnataka 560038", "Meera Sharma (+919876543211)", "O+", today, "Verified", registrar_id),
            ("PAT-{year}-0002", "Priya Menon", date(1988, 11, 23), "Female", "+919811223344", "priya.menon@example.com",
             "28 Marine Drive, Kochi, Kerala 682031", "Suresh Menon (+919811223345)", "A+", today, "Active", registrar_id),
            ("PAT-{year}-0003", "Vikramaditya Kulkarni", date(1975, 3, 9), "Male", "+919765432109", "vikram.kulkarni@example.com",
             "75 FC Road, Shivajinagar, Pune, Maharashtra 411004", "Anjali Kulkarni (+919765432108)", "B+", today - timedelta(days=1), "Verified", registrar_id),
            ("PAT-{year}-0004", "Neha Gupta", date(1996, 8, 19), "Female", "+919900112233", "neha.gupta@example.com",
             "19 Park Street, Salt Lake Sector V, Kolkata, West Bengal 700091", "Rajesh Gupta (+919900112234)", "AB+", today - timedelta(days=2), "Active", registrar_id),
            ("PAT-{year}-0005", "Daniel Fernandes", date(1983, 1, 30), "Male", "+919822334455", "daniel.fernandes@example.com",
             "504 Bandra West, Hill Road, Mumbai, Maharashtra 400050", "Clara Fernandes (+919822334456)", "O-", today - timedelta(days=3), "Verified", admin_id),
            ("PAT-{year}-0006", "Sneha Reddy", date(2001, 7, 12), "Female", "+919849012345", "sneha.reddy@example.com",
             "88 Jubilee Hills Road No 36, Hyderabad, Telangana 500033", "Kiran Reddy (+919849012346)", "B-", today - timedelta(days=4), "Active", registrar_id),
            ("PAT-{year}-0007", "Mohammed Faizan", date(1969, 12, 2), "Male", "+919911223300", "faizan.m@example.com",
             "12 Hazratganj Marg, Lucknow, Uttar Pradesh 226001", "Zoya Faizan (+919911223301)", "A-", today - timedelta(days=5), "Pending Review", registrar_id),
        ]

        created_patients = []
        for row in fictional_patients:
            pid_tmpl, name, dob, gender, mobile, email, addr, emergency, bg, reg_dt, status_val, creator_id = row
            pid = pid_tmpl.format(year=year)
            patient = Patient(
                patient_id=pid,
                full_name=name,
                date_of_birth=dob,
                age=calculate_age(dob),
                gender=gender,
                mobile_number=mobile,
                email=email,
                address=addr,
                emergency_contact=emergency,
                blood_group=bg,
                registration_date=reg_dt,
                registration_status=status_val,
                created_by_id=creator_id,
            )
            db.add(patient)
            created_patients.append(patient)

        db.flush()

        seq = db.query(PatientIdSequence).filter(PatientIdSequence.reg_year == year).first()
        if not seq:
            db.add(PatientIdSequence(reg_year=year, last_sequence=len(created_patients)))
        else:
            seq.last_sequence = max(seq.last_sequence, len(created_patients))

        db.add_all(
            [
                RegistrationLog(
                    patient_id=created_patients[0].id,
                    patient_code=created_patients[0].patient_id,
                    action="registered",
                    status="success",
                    performed_by_id=registrar_id,
                    details="Initial fictional patient profile seeded",
                ),
                RegistrationLog(
                    patient_id=created_patients[1].id,
                    patient_code=created_patients[1].patient_id,
                    action="ai_assisted_registration",
                    status="success",
                    performed_by_id=registrar_id,
                    details="Fictional patient registered via AI assistant workflow",
                ),
                DuplicateReviewLog(
                    candidate_name="Aarav S. Sharma",
                    candidate_dob=date(1991, 5, 14),
                    candidate_mobile="+919876543210",
                    candidate_email="aarav.sharma@example.com",
                    matched_patient_id=created_patients[0].id,
                    similarity_score=94.50,
                    match_reasons="Exact mobile number match; Exact date of birth match; High name similarity (91%)",
                    decision="pending",
                    notes="Awaiting front-desk verification",
                ),
            ]
        )

    db.commit()


def main() -> None:
    print("Initializing Intelligent Patient Registration Agent database...")
    create_mysql_database_if_needed()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
        seed_initial_data(db)
    print("Database setup and fictional sample seeding completed successfully.")


if __name__ == "__main__":
    main()
