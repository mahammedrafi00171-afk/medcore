"""Pytest fixtures providing an isolated SQLite database per test session/function."""

from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.auth import hash_password  # noqa: E402
from app.database import Base, build_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402


@pytest.fixture()
def test_db_engine(tmp_path):
    db_file = tmp_path / "test_healthcare.db"
    engine = build_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session_factory(test_db_engine):
    return sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine, future=True)


@pytest.fixture()
def client(db_session_factory):
    # Seed three fictional staff roles: admin, staff, doctor
    with db_session_factory() as db:
        db.add_all(
            [
                User(
                    username="admin",
                    email="admin@medcore.test",
                    full_name="Dr. Kavita Rao",
                    hashed_password=hash_password("Admin@1234"),
                    role="admin",
                    department="Administration",
                    is_active=True,
                ),
                User(
                    username="registrar",
                    email="staff@medcore.test",
                    full_name="Arjun Nair",
                    hashed_password=hash_password("Staff@1234"),
                    role="staff",
                    department="Registration",
                    is_active=True,
                ),
                User(
                    username="dr.mehta",
                    email="doctor@medcore.test",
                    full_name="Dr. Rohan Mehta",
                    hashed_password=hash_password("Doctor@1234"),
                    role="doctor",
                    department="Medicine",
                    is_active=True,
                ),
            ]
        )
        db.commit()

    def _override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
