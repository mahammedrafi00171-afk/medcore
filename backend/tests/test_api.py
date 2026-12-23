"""End-to-end automated tests for Intelligent Patient Registration Agent."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date

from app.models import RegistrationLog
from app.services.patient_id_service import generate_next_patient_id


def _auth_headers(client, username: str, password: str) -> dict:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_authentication_rbac(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    # Unauthenticated blocked
    assert client.get("/api/patients").status_code == 401

    # Wrong password rejected
    bad = client.post("/api/auth/login", json={"username": "registrar", "password": "WrongPassword"})
    assert bad.status_code == 401

    # Role-based access control
    staff_headers = _auth_headers(client, "registrar", "Staff@1234")
    doctor_headers = _auth_headers(client, "dr.mehta", "Doctor@1234")
    admin_headers = _auth_headers(client, "admin", "Admin@1234")

    # Staff cannot list admin users
    assert client.get("/api/auth/users", headers=staff_headers).status_code == 403
    assert client.get("/api/auth/users", headers=admin_headers).status_code == 200

    # Doctor cannot register a patient directly (read-only clinical profile access)
    payload = {
        "full_name": "Rohan Verma",
        "date_of_birth": "1990-04-12",
        "gender": "Male",
        "mobile_number": "+919876543210",
        "email": "rohan.verma@example.com",
        "address": "12 MG Road, Bengaluru",
        "emergency_contact": "Seema Verma 9876543211",
        "blood_group": "O+",
    }
    assert client.post("/api/patients", json=payload, headers=doctor_headers).status_code == 403


def test_patient_validation_and_registration_flow(client):
    headers = _auth_headers(client, "registrar", "Staff@1234")

    # Invalid future DOB & short phone rejected
    invalid_payload = {
        "full_name": "Test Patient",
        "date_of_birth": "2099-01-01",
        "gender": "Male",
        "mobile_number": "12345",
        "email": "not-an-email",
        "address": "12 Main St",
        "emergency_contact": "9876543210",
    }
    bad_res = client.post("/api/patients", json=invalid_payload, headers=headers)
    assert bad_res.status_code == 422

    # Valid registration creates PAT-YYYY-0001 and computes age
    valid_payload = {
        "full_name": "Ananya Deshmukh",
        "date_of_birth": "1993-05-14",
        "gender": "Female",
        "mobile_number": "+919876512340",
        "email": "ananya.d@example.com",
        "address": "24 Koregaon Park, Pune 411001",
        "emergency_contact": "Kabir Deshmukh 9876512349",
        "blood_group": "O+",
        "ai_assisted": True,
    }
    res = client.post("/api/patients", json=valid_payload, headers=headers)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["status"] == "registered"
    patient = body["patient"]
    year = date.today().year
    assert patient["patient_id"] == f"PAT-{year}-0001"
    assert patient["age"] >= 30

    # Search, view, and update patient profile
    search_res = client.get("/api/patients?q=Ananya", headers=headers)
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1

    update_res = client.put(
        f"/api/patients/{patient['patient_id']}",
        json={"registration_status": "Verified", "blood_group": "A+"},
        headers=headers,
    )
    assert update_res.status_code == 200
    assert update_res.json()["registration_status"] == "Verified"
    assert update_res.json()["blood_group"] == "A+"


def test_duplicate_detection_and_staff_review_workflow(client, db_session_factory):
    headers = _auth_headers(client, "registrar", "Staff@1234")

    # Register initial patient
    base_patient = {
        "full_name": "Aarav Sharma",
        "date_of_birth": "1991-05-14",
        "gender": "Male",
        "mobile_number": "+919876543210",
        "email": "aarav.sharma@example.com",
        "address": "142 Indiranagar, Bengaluru",
        "emergency_contact": "Meera Sharma 9876543211",
        "blood_group": "O+",
    }
    r1 = client.post("/api/patients", json=base_patient, headers=headers)
    assert r1.status_code == 201
    existing_patient = r1.json()["patient"]

    # Attempt near-duplicate registration (slight typo in name, same mobile & DOB)
    fuzzy_candidate = {
        "full_name": "Aarav Shrama",
        "date_of_birth": "1991-05-14",
        "gender": "Male",
        "mobile_number": "9876543210",
        "email": "aarav.s@example.com",
        "address": "142 Indiranagar 100ft Rd, Bengaluru",
        "emergency_contact": "Meera Sharma 9876543211",
        "blood_group": "O+",
    }
    r2 = client.post("/api/patients", json=fuzzy_candidate, headers=headers)
    assert r2.status_code == 201
    dup_body = r2.json()
    assert dup_body["status"] == "duplicate_review_required"
    assert dup_body["duplicate_check"]["has_potential_duplicates"] is True
    assert dup_body["duplicate_check"]["matches"][0]["matched_patient"]["patient_id"] == existing_patient["patient_id"]

    # Staff confirms this IS the existing patient -> no new record created, existing untouched
    rev_existing = client.post(
        "/api/duplicates/review",
        json={
            "decision": "existing_patient_confirmed",
            "matched_patient_id": existing_patient["id"],
            "candidate_data": fuzzy_candidate,
            "notes": "Verified returning patient at front desk",
        },
        headers=headers,
    )
    assert rev_existing.status_code == 200
    assert rev_existing.json()["patient"]["patient_id"] == existing_patient["patient_id"]
    assert client.get("/api/patients", headers=headers).json()["total"] == 1

    # Staff confirms another flagged candidate is a distinct new patient -> issues PAT-YYYY-0002
    rev_new = client.post(
        "/api/duplicates/review",
        json={
            "decision": "new_patient_confirmed",
            "matched_patient_id": existing_patient["id"],
            "candidate_data": {
                **fuzzy_candidate,
                "full_name": "Aarav Sharma Jr",
                "mobile_number": "+919876599999",
                "email": "aarav.jr@example.com",
            },
            "notes": "Confirmed distinct family member",
        },
        headers=headers,
    )
    assert rev_new.status_code == 200
    year = date.today().year
    assert rev_new.json()["patient"]["patient_id"] == f"PAT-{year}-0002"
    assert client.get("/api/patients", headers=headers).json()["total"] == 2

    # Ensure registration_logs do NOT leak sensitive PII
    with db_session_factory() as db:
        logs = db.query(RegistrationLog).all()
        assert len(logs) >= 3
        for log in logs:
            details = log.details or ""
            assert "9876543210" not in details
            assert "aarav.sharma@example.com" not in details
            assert "Indiranagar" not in details


def test_concurrent_patient_id_generation(db_session_factory):
    """Verify simultaneous registrations never generate duplicate PAT-YYYY-NNNN IDs."""

    def _worker(_idx: int) -> str:
        with db_session_factory() as db:
            pid = generate_next_patient_id(db, date(2026, 6, 15))
            db.commit()
            return pid

    with ThreadPoolExecutor(max_workers=8) as pool:
        generated_ids = list(pool.map(_worker, range(12)))

    assert len(generated_ids) == 12
    assert len(set(generated_ids)) == 12
    for pid in generated_ids:
        assert pid.startswith("PAT-2026-")


def test_ai_assistant_conversational_and_confirmation_flow(client):
    headers = _auth_headers(client, "registrar", "Staff@1234")

    # Turn 1: partial details
    t1 = client.post(
        "/api/ai/chat",
        json={"message": "Register Meera Krishnan, female, born 22 Aug 1995"},
        headers=headers,
    )
    assert t1.status_code == 200
    d1 = t1.json()
    sid = d1["session_id"]
    assert d1["extracted_fields"]["full_name"] == "Meera Krishnan"
    assert d1["extracted_fields"]["date_of_birth"] == "1995-08-22"
    assert d1["extracted_fields"]["gender"] == "Female"
    assert d1["ready_for_confirmation"] is False
    assert "mobile_number" in d1["missing_required_fields"]

    # Turn 2: remaining details
    t2 = client.post(
        "/api/ai/chat",
        json={
            "session_id": sid,
            "message": (
                "mobile 9845011223, email meera.k@example.com, "
                "address 18 Residency Road, Bengaluru, emergency contact Vikram Krishnan 9845011224, "
                "blood group AB+"
            ),
        },
        headers=headers,
    )
    assert t2.status_code == 200
    d2 = t2.json()
    assert d2["ready_for_confirmation"] is True
    assert d2["user_confirmed"] is False
    assert d2["completion_percentage"] == 100
    assert d2["extracted_fields"]["blood_group"] == "AB+"

    # Turn 3: explicit confirmation
    t3 = client.post(
        "/api/ai/chat",
        json={"session_id": sid, "message": "confirm"},
        headers=headers,
    )
    assert t3.status_code == 200
    d3 = t3.json()
    assert d3["user_confirmed"] is True


def test_dashboard_stats_and_charts(client):
    headers = _auth_headers(client, "admin", "Admin@1234")
    client.post(
        "/api/patients",
        json={
            "full_name": "Kavya Iyer",
            "date_of_birth": "1994-03-10",
            "gender": "Female",
            "mobile_number": "+919988776655",
            "email": "kavya.iyer@example.com",
            "address": "9 Besant Nagar, Chennai",
            "emergency_contact": "Ravi Iyer 9988776654",
            "blood_group": "B+",
        },
        headers=headers,
    )

    stats = client.get("/api/dashboard/stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["total_patients"] == 1
    assert stats.json()["todays_registrations"] == 1

    charts = client.get("/api/dashboard/charts", headers=headers)
    assert charts.status_code == 200
    assert len(charts.json()["daily_registrations"]) == 7

    recent = client.get("/api/dashboard/recent", headers=headers)
    assert recent.status_code == 200
    assert len(recent.json()["recent_patients"]) == 1
