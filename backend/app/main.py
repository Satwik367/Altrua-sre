import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import alerts, auth, cloud, deps, incidents, users
from app.config import get_settings
from app.db.base_class import Base
from app.db.init_db import init_db, upgrade_schema
from app.db.session import SessionLocal, engine

# Make sure models are imported so Base knows about them
from app.models import user, cloud as cloud_models, incident  # noqa: F401
from app.models.incident import Incident
from app.services.analysis import get_engine

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("altrua")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables, then add any new columns to an older database file
    Base.metadata.create_all(bind=engine)
    added = upgrade_schema(engine, Base)
    if added:
        logger.info("Database upgraded, new columns: %s", ", ".join(added))
    db = SessionLocal()
    init_db(db)
    # An analysis interrupted by a restart must not stay "pending" for ever
    stuck = db.query(Incident).filter(Incident.analysis_status == "pending").all()
    for item in stuck:
        item.analysis_status = "failed"
        item.diagnosis = "Analysis was interrupted by a server restart. Use Re-analyse."
    db.commit()
    db.close()
    # Build the runbook index once at start-up
    retriever = get_engine().retriever
    logger.info("Runbook index ready: %d sections", len(retriever.chunks))
    yield


app = FastAPI(title="Altrua SRE Enterprise API", version="2.0.0", lifespan=lifespan)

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
app.include_router(alerts.router, prefix="/api/v1/alerts", tags=["Alerts"])


@app.get("/api/v1/health")
def health_check():
    return {"status": "Enterprise Core Online", "version": "2.0.0"}


@app.get("/api/v1/ai/status", tags=["AI"])
async def ai_status(current_user=Depends(deps.get_current_user)):
    """Tells the console what the AI layer is really doing right now."""
    settings = get_settings()
    ai = get_engine()
    reachable = False if settings.ollama_mock else await ai.llm_client.check_health()
    if settings.ollama_mock:
        mode = "mock"
    elif reachable:
        mode = "llm"
    else:
        mode = "runbook"
    return {
        "mode": mode,  # llm = real model, mock = canned demo answers, runbook = LLM offline
        "ollama_host": settings.ollama_host,
        "ollama_model": settings.ollama_model,
        "ollama_reachable": reachable,
        "runbooks_indexed": len({c.source_file for c in ai.retriever.chunks}),
        "runbook_sections": len(ai.retriever.chunks),
        "confidence_threshold": settings.low_confidence_threshold,
        "execution_mode": settings.execution_mode,
    }
