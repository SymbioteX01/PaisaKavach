"""Repeatable demo reset endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.seed import seed_demo_data
from app.database.session import get_db

router = APIRouter(tags=["Demo"])


@router.post("/demo/reset")
def reset_demo(db: Session = Depends(get_db)) -> dict:
    summary = seed_demo_data(db, force_reset=True)
    return {
        "reset": True,
        "message": "Synthetic demo dataset restored to its exact starting state.",
        **summary,
    }
