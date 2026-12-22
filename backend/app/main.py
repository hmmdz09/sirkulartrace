"""FastAPI application entrypoint, lifespan ML & DB initialization, and CORS configuration."""

from contextlib import asynccontextmanager
import os
import threading
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import app.database as db_module
from app.ml.classifier import get_trained_pipeline
from app.routers import batches, compliance, dashboard, dpp, events, iot, lab, matching
from app.services.seed_service import seed_initial_simulation_data

_INIT_LOCK = threading.Lock()
_INITIALIZED = False


def initialize_system(seed: bool = True) -> None:
    """Ensure ML artifacts exist, DB tables are created, and initial East Java simulation data is seeded."""
    global _INITIALIZED
    get_trained_pipeline()
    db_module.Base.metadata.create_all(bind=db_module.engine)
    if seed:
        with db_module.SessionLocal() as session:
            seed_initial_simulation_data(session)
    _INITIALIZED = True


def ensure_system_initialized() -> None:
    if _INITIALIZED:
        return
    with _INIT_LOCK:
        if not _INITIALIZED:
            initialize_system(seed=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_system(seed=True)
    yield


app = FastAPI(
    title="SirkularTrace API",
    description=(
        "Platform Industrial Symbiosis & Digital Product Passport (DPP) Berbasis AI + Simulasi IoT "
        "untuk Ketertelusuran Limbah Industri & Kepatuhan ESG/Pertek (Purwarupa TKT 3-4)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

_default_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
]
_extra_origins = [
    o.strip().rstrip("/")
    for o in os.environ.get("CORS_ORIGINS", "").split(",")
    if o.strip()
]
_allow_all_origins = _extra_origins == ["*"]
_origin_regex = os.environ.get(
    "CORS_ORIGIN_REGEX",
    r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$|^https://[a-zA-Z0-9-]+\.(vercel\.app|onrender\.com|up\.railway\.app|trycloudflare\.com)$",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if _allow_all_origins else [*_default_origins, *_extra_origins],
    allow_origin_regex=None if _allow_all_origins else _origin_regex,
    allow_credentials=not _allow_all_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _cold_start_init_middleware(request: Request, call_next):
    ensure_system_initialized()
    return await call_next(request)

app.include_router(dashboard.router)
app.include_router(batches.router)
app.include_router(iot.router)
app.include_router(matching.router)
app.include_router(compliance.router)
app.include_router(dpp.router)
app.include_router(lab.router)
app.include_router(events.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "SirkularTrace Backend API",
        "trl_stage": "TKT 3-4",
    }
