"""FastAPI application entrypoint for Intelligent Patient Registration Agent."""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import ai_assistant, auth, dashboard, duplicates, patients

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("patient_registration.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create tables if running against a fresh DB and verify connectivity safely."""
    try:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            # Ensure default fictional staff/patient seed exists if users table is empty
            from app.models import User
            if db.query(User).count() == 0:
                import sys
                from pathlib import Path

                root_dir = Path(__file__).resolve().parent.parent.parent
                if str(root_dir) not in sys.path:
                    sys.path.insert(0, str(root_dir))
                from database.setup_db import seed_initial_data

                seed_initial_data(db)
        logger.info("Database initialization check completed.")
    except Exception as exc:
        logger.warning("Database startup initialization skipped or deferred: %s", type(exc).__name__)
    yield


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="AI-powered hospital patient registration, fuzzy duplicate detection, and digital patient profile system.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Return structured, user-friendly validation errors without echoing sensitive raw payloads."""
    errors = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
        errors.append({"field": loc or "request", "message": err.get("msg", "Invalid value")})
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Validation failed for one or more fields.", "errors": errors},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    """Prevent sensitive internal stack traces or patient payloads from leaking in error responses."""
    logger.error("Unhandled API exception type=%s", type(exc).__name__)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred while processing the request."},
    )


app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(duplicates.router)
app.include_router(ai_assistant.router)
app.include_router(dashboard.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    """Service health endpoint."""
    return {"status": "healthy", "service": settings.app_name}
