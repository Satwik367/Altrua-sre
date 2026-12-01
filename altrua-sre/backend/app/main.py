from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy import text
from app.api import auth, cloud, users, incidents
from app.db.session import engine, SessionLocal
from app.db.base_class import Base
from app.db.init_db import init_db

# Make sure models are imported so Base knows about them
from app.models import user, cloud as cloud_models, incident

from fastapi.requests import Request
from fastapi.responses import JSONResponse


def _ensure_incident_columns():
    """Safely add Phase 2 Review 1 columns to an existing SQLite incidents table."""
    new_columns = {
        "action": "VARCHAR",
        "target": "VARCHAR",
        "playbook": "VARCHAR",
        "confidence": "FLOAT",
        "diagnosis": "TEXT",
        "evidence": "TEXT",
        "safety_notes": "TEXT",
        "approval_required": "BOOLEAN DEFAULT 1",
        "validation_reasons": "TEXT",
        "execution_status": "VARCHAR",
        "execution_output": "TEXT",
        "resolved_at": "DATETIME",
    }
    with engine.connect() as conn:
        existing = {
            row[1]
            for row in conn.execute(text("PRAGMA table_info(incidents)")).fetchall()
        }
        for col_name, col_type in new_columns.items():
            if col_name not in existing:
                conn.execute(text(f"ALTER TABLE incidents ADD COLUMN {col_name} {col_type}"))
        conn.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables and migrate any missing columns on existing DB
    Base.metadata.create_all(bind=engine)
    _ensure_incident_columns()
    # Seed default users
    db = SessionLocal()
    init_db(db)
    db.close()
    yield


app = FastAPI(title="Altrua SRE Enterprise API", version="1.0.0", lifespan=lifespan)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    import traceback
    traceback.print_exc()
    return JSONResponse(status_code=500, content={"detail": str(exc), "trace": traceback.format_exc()})


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(cloud.router, prefix="/api/v1/cloud", tags=["Cloud Fleet"])
app.include_router(users.router, prefix="/api/v1/users", tags=["IAM"])
app.include_router(incidents.router, prefix="/api/v1/incidents", tags=["Incidents"])


@app.get("/api/v1/health")
def health_check():
    return {"status": "Enterprise Core Online", "version": "1.0.0"}
