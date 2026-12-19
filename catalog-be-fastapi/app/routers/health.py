from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health():
    settings = get_settings()
    return {
        "status": True,
        "message": "ok",
        "data": {
            "service": settings.app_name,
            "env": settings.app_env,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    }


@router.get("/info")
def info():
    settings = get_settings()
    return {
        "status": True,
        "data": {
            "name": settings.app_name,
            "version": "0.1.0-phase1",
            "framework": "FastAPI",
            "database": "PostgreSQL (configured via DATABASE_URL)",
            "auth": "JWT Bearer",
            "docs": "/docs",
            "health": "/api/health",
        },
    }
