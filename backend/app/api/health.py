"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "service": "paisakavach-api",
        "version": "0.1.0",
        "database_connected": db_ok,
        "database_mode": "sqlite_fallback" if settings.is_sqlite else "postgresql",
        "demo_mode": True,
        "real_bank_connection": False,
        "tamper_demo_enabled": settings.enable_tamper_demo,
    }
