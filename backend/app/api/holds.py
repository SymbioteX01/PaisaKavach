"""Hold recommendation human-decision endpoints (simulated demo decisions only)."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.cases import _serialize_hold
from app.database.seed import append_ledger_entry
from app.database.session import get_db
from app.models.entities import Account, Case, Hold
from app.schemas.api import HoldDecisionRequest

router = APIRouter(tags=["Holds"])

_ACTION_TO_STATUS = {
    "approve_demo": "approved_demo",
    "send_to_review": "pending_review",
    "reject": "rejected",
}

_ACTION_TO_CASE_STATUS = {
    "approve_demo": "approved_demo",
    "send_to_review": "pending_review",
    "reject": "traced",
}


@router.post("/holds/{hold_id}/decision")
def decide_hold(hold_id: str, payload: HoldDecisionRequest, db: Session = Depends(get_db)) -> dict:
    hold = db.get(Hold, hold_id)
    if hold is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Hold '{hold_id}' not found.")

    target_status = _ACTION_TO_STATUS[payload.action]

    # Idempotent safe retry: same key & same target status returns existing record without duplicating ledger.
    if (
        payload.idempotency_key
        and hold.decision_idempotency_key == payload.idempotency_key
        and hold.status == target_status
    ):
        acc = db.get(Account, hold.account_id)
        return {
            "idempotent_replay": True,
            "hold": _serialize_hold(hold, acc),
            "message": f"Decision '{target_status}' was already recorded with this request key.",
            "real_bank_action": False,
        }

    # Prevent conflicting duplicate decisions on an already-decided hold (allow moving pending_review -> final decision).
    if hold.status in ("approved_demo", "rejected", "superseded") and hold.status != target_status:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Hold '{hold_id}' already has recorded status '{hold.status}'. "
                "Conflicting duplicate decisions are blocked. Reset the demo to test another path."
            ),
        )
    if hold.status == target_status and not payload.idempotency_key:
        acc = db.get(Account, hold.account_id)
        return {
            "idempotent_replay": True,
            "hold": _serialize_hold(hold, acc),
            "message": f"Hold '{hold_id}' is already marked '{target_status}'.",
            "real_bank_action": False,
        }

    now = datetime.now(timezone.utc).replace(microsecond=0)
    previous_status = hold.status
    hold.status = target_status
    hold.reviewed_by = payload.reviewer_label.strip()
    hold.decision_note = payload.note.strip() or None
    hold.decision_idempotency_key = payload.idempotency_key
    hold.updated_at = now

    case = db.get(Case, hold.case_id)
    if case is not None:
        case.status = _ACTION_TO_CASE_STATUS[payload.action]
        case.updated_at = now

    append_ledger_entry(
        db,
        case_id=hold.case_id,
        action=f"hold_{target_status}",
        actor_label=hold.reviewed_by,
        created_at=now,
        payload={
            "hold_id": hold.id,
            "account_id": hold.account_id,
            "proposed_amount_paise": int(hold.proposed_amount_paise),
            "previous_status": previous_status,
            "new_status": target_status,
            "decision_note": hold.decision_note or "",
            "real_bank_action": False,
        },
    )

    db.commit()
    db.refresh(hold)
    acc = db.get(Account, hold.account_id)
    return {
        "idempotent_replay": False,
        "hold": _serialize_hold(hold, acc),
        "message": (
            "Simulated approval recorded in the demo audit log. No real bank funds were frozen."
            if target_status == "approved_demo"
            else "Review status recorded in the demo audit log. Human review remains pending."
            if target_status == "pending_review"
            else "Proposal marked rejected in the demo audit log."
        ),
        "real_bank_action": False,
    }
