"""Sales Club Market Intelligence — FastAPI Application Entry Point."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.config import get_settings
from app.database import engine, Base
from app.api.auth_routes import router as auth_router
from app.api.client_routes import router as client_router
from app.api.report_routes import router as report_router
from app.api.dashboard_routes import router as dashboard_router
from app.api.user_routes import router as user_router
from app.services.scheduler import start_scheduler, stop_scheduler

settings = get_settings()

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info("🚀 Sales Club Intelligence starting up...")
    Base.metadata.create_all(bind=engine)

    # Ensure reports storage directory exists
    Path(settings.reports_storage_path).mkdir(parents=True, exist_ok=True)

    # Start scheduler
    start_scheduler()
    logger.info("✅ Application ready")

    yield

    # Shutdown
    stop_scheduler()
    logger.info("👋 Sales Club Intelligence shutting down")


app = FastAPI(
    title="Sales Club Market Intelligence",
    description="Ferramenta de inteligência competitiva estratégica para clientes Elite do Sales Club",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "https://intel.mudacao.com.br",
        settings.app_url,
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth_router)
app.include_router(client_router)
app.include_router(report_router)
app.include_router(dashboard_router)
app.include_router(user_router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "Sales Club Intelligence"}


# ── CLI: Create initial admin user ─────────────────────────────
def create_admin():
    """CLI utility to create the initial admin user."""
    import sys
    from app.database import SessionLocal
    from app.models.models import User
    from app.auth import hash_password

    if len(sys.argv) < 4:
        print("Usage: python -m app.main create_admin <email> <password> <name>")
        return

    email, password, name = sys.argv[1], sys.argv[2], " ".join(sys.argv[3:])

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            print(f"User {email} already exists")
            return

        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name=name,
            is_superadmin=True,
        )
        db.add(user)
        db.commit()
        print(f"✅ Admin user created: {email}")
    finally:
        db.close()
