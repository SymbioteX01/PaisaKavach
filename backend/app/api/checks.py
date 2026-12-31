"""Scam-warning message & UPI format checking endpoints."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.entities import CheckRecord
from app.schemas.api import CheckRequest
from app.services.risk_scoring import analyze_input, list_scoring_rules

router = APIRouter(tags=["Check"])


@router.get("/check/rules")
def get_check_rules() -> dict:
    return {
        "rules": list_scoring_rules(),
        "score_cap": 100,
        "note": "Transparent deterministic rules. No external LLM or API key required.",
    }


@router.post("/check", status_code=status.HTTP_200_OK)
def run_check(payload: CheckRequest, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    try:
        result = analyze_input(payload.text, payload.input_kind)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    check_id = f"chk_{uuid.uuid4().hex[:12]}"
    created_at = datetime.now(timezone.utc).replace(microsecond=0)

    if payload.persist:
        stored_preview = result["input_preview"] if settings.store_minimized_check_previews else "[preview-not-stored]"
        row = CheckRecord(
            id=check_id,
            input_kind=result["input_kind"],
            input_sha256=result["input_sha256"],
            input_preview=stored_preview,
            input_length=result["input_length"],
            score=result["score"],
            verdict=result["verdict"],
            verdict_label=result["verdict_label"],
            reasons_json=json.dumps(result["reasons"]),
            next_action=result["next_action"],
            demo_status="synthetic_demo",
            created_at=created_at,
        )
        db.add(row)
        db.commit()

    return {
        "id": check_id if payload.persist else None,
        "persisted": payload.persist,
        "created_at": created_at.isoformat(),
        **result,
    }


@router.get("/checks")
def list_checks(db: Session = Depends(get_db)) -> dict:
    rows = db.execute(select(CheckRecord).order_by(CheckRecord.created_at.desc()).limit(25)).scalars().all()
    return {
        "checks": [
            {
                "id": row.id,
                "input_kind": row.input_kind,
                "input_preview": row.input_preview,
                "input_length": row.input_length,
                "score": row.score,
                "verdict": row.verdict,
                "verdict_label": row.verdict_label,
                "reasons": json.loads(row.reasons_json or "[]"),
                "next_action": row.next_action,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ],
        "retention_note": (
            "Data minimization: only SHA-256 hash and a short redacted preview are saved. "
            "Users can delete demo check records at any time."
        ),
    }


@router.delete("/checks/{check_id}")
def delete_check(check_id: str, db: Session = Depends(get_db)) -> dict:
    row = db.get(CheckRecord, check_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Check '{check_id}' not found.")
    db.execute(delete(CheckRecord).where(CheckRecord.id == check_id))
    db.commit()
    return {"deleted": True, "id": check_id}
