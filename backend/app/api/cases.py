"""Case management, tracing, complaint draft, account risk, and audit-verification endpoints."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.seed import append_ledger_entry, ledger_entry_to_view, run_trace_for_case, to_utc_iso
from app.database.session import get_db
from app.models.entities import Account, Case, Hold, LedgerEntry, Transaction
from app.schemas.api import CreateCaseRequest
from app.services.account_risk_model import score_account_behavior
from app.services.audit_chain import build_disposable_tamper_demo, verify_chain
from app.services.complaint_draft import generate_complaint_draft
from app.services.hold_recommendations import build_hold_recommendations
from app.services.money import format_inr

router = APIRouter(tags=["Cases"])


def _get_case_or_404(db: Session, case_id: str) -> Case:
    case = db.get(Case, case_id)
    if case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Case '{case_id}' was not found.")
    return case


def _serialize_hold(hold: Hold, account: Account | None) -> dict:
    return {
        "id": hold.id,
        "case_id": hold.case_id,
        "account_id": hold.account_id,
        "account_label": account.account_label if account else hold.account_id,
        "holder_name": account.holder_name if account else hold.account_id,
        "proposed_amount_paise": int(hold.proposed_amount_paise),
        "account_total_balance_paise": int(hold.account_total_balance_paise),
        "unattributed_balance_paise": int(hold.unattributed_balance_paise),
        "reasons": json.loads(hold.reasons_json or "[]"),
        "supporting_tx_ids": json.loads(hold.supporting_tx_ids_json or "[]"),
        "known_facts": json.loads(hold.known_facts_json or "[]"),
        "uncertainties": json.loads(hold.uncertainties_json or "[]"),
        "status": hold.status,
        "reviewed_by": hold.reviewed_by,
        "decision_note": hold.decision_note,
        "created_at": to_utc_iso(hold.created_at),
        "updated_at": to_utc_iso(hold.updated_at),
    }


def _serialize_case(case: Case, db: Session) -> dict:
    victim = db.get(Account, case.victim_account_id)
    holds_count = len(db.execute(select(Hold.id).where(Hold.case_id == case.id)).all())
    tx_count = len(db.execute(select(Transaction.id).where(Transaction.case_id == case.id)).all())
    return {
        "id": case.id,
        "title": case.title,
        "summary": case.summary,
        "victim_account_id": case.victim_account_id,
        "victim_label": victim.account_label if victim else case.victim_account_id,
        "disputed_amount_paise": int(case.disputed_amount_paise),
        "disputed_amount_formatted": format_inr(int(case.disputed_amount_paise)),
        "status": case.status,
        "attribution_policy": case.attribution_policy,
        "related_check_id": case.related_check_id,
        "transaction_count": tx_count,
        "hold_count": holds_count,
        "demo_status": case.demo_status,
        "created_at": to_utc_iso(case.created_at),
        "updated_at": to_utc_iso(case.updated_at),
    }


@router.get("/cases")
def list_cases(db: Session = Depends(get_db)) -> dict:
    rows = db.execute(select(Case).order_by(Case.created_at.asc())).scalars().all()
    return {
        "cases": [_serialize_case(row, db) for row in rows],
        "default_case_id": "case_asha_001" if any(r.id == "case_asha_001" for r in rows) else (rows[0].id if rows else None),
    }


@router.post("/cases", status_code=status.HTTP_201_CREATED)
def create_case(payload: CreateCaseRequest, db: Session = Depends(get_db)) -> dict:
    suffix = uuid.uuid4().hex[:8]
    case_id = f"case_custom_{suffix}"
    now = datetime.now(timezone.utc).replace(microsecond=0)

    victim_acc = Account(
        id=f"acc_victim_{suffix}",
        holder_name=f"{payload.victim_name} (Synthetic Demo)",
        account_label=payload.victim_name,
        account_type="victim",
        opening_balance_paise=payload.disputed_amount_paise,
        is_hold_eligible=False,
        metadata_json=json.dumps({"created_from": "custom_demo_case"}),
        created_at=now,
    )
    db.add(victim_acc)

    if payload.include_sample_hops:
        mid_a = Account(
            id=f"acc_mid_{suffix}",
            holder_name="Intermediary Account (Synthetic)",
            account_label="Relay A",
            account_type="intermediary",
            opening_balance_paise=0,
            is_hold_eligible=True,
            metadata_json=json.dumps({"account_age_days": 18, "median_exit_hours": 0.4, "distinct_unrelated_senders": 8}),
            created_at=now,
        )
        recip = Account(
            id=f"acc_recip_{suffix}",
            holder_name="Recipient Shop (Synthetic)",
            account_label="Recipient",
            account_type="recipient",
            opening_balance_paise=2_000_000,  # ₹20,000 unrelated prior balance
            is_hold_eligible=True,
            metadata_json=json.dumps({"account_age_days": 700, "median_exit_hours": 84.0, "distinct_unrelated_senders": 3}),
            created_at=now,
        )
        cash = Account(
            id=f"acc_cash_{suffix}",
            holder_name="Cash Withdrawal (External Exit)",
            account_label="Cash",
            account_type="cash_withdrawal",
            opening_balance_paise=0,
            is_hold_eligible=False,
            metadata_json=json.dumps({"role_note": "External exit — not freezeable."}),
            created_at=now,
        )
        db.add_all([mid_a, recip, cash])

    case = Case(
        id=case_id,
        title=payload.title.strip(),
        summary=payload.summary.strip() or f"Custom synthetic demo case created for {format_inr(payload.disputed_amount_paise)}.",
        victim_account_id=victim_acc.id,
        disputed_amount_paise=payload.disputed_amount_paise,
        status="traced" if payload.include_sample_hops else "open",
        attribution_policy=payload.attribution_policy,
        related_check_id=payload.related_check_id,
        demo_status="synthetic_demo",
        created_at=now,
        updated_at=now,
    )
    db.add(case)
    db.flush()

    if payload.include_sample_hops:
        # Exact integer split: 20% retained in Relay A, 30% to Recipient, 50% cash exit (sum == disputed)
        retained_a = payload.disputed_amount_paise // 5
        remaining = payload.disputed_amount_paise - retained_a
        to_recipient = (remaining * 3) // 8
        to_cash = remaining - to_recipient
        if remaining > 0:
            db.add(
                Transaction(
                    id=f"tx_{suffix}_1",
                    case_id=case_id,
                    from_account_id=victim_acc.id,
                    to_account_id=f"acc_mid_{suffix}",
                    destination_type="account",
                    amount_paise=payload.disputed_amount_paise,
                    occurred_at=now,
                    transaction_reference=f"CUSTOM-{suffix.upper()}-1",
                    metadata_json=json.dumps({"channel": "UPI (synthetic)"}),
                )
            )
            db.add(
                Transaction(
                    id=f"tx_{suffix}_2",
                    case_id=case_id,
                    from_account_id=f"acc_mid_{suffix}",
                    to_account_id=f"acc_recip_{suffix}",
                    destination_type="account",
                    amount_paise=to_recipient,
                    occurred_at=now + timedelta(minutes=5),
                    transaction_reference=f"CUSTOM-{suffix.upper()}-2",
                    metadata_json=json.dumps({"channel": "UPI (synthetic)"}),
                )
            ) if to_recipient > 0 else None
            db.add(
                Transaction(
                    id=f"tx_{suffix}_3",
                    case_id=case_id,
                    from_account_id=f"acc_mid_{suffix}",
                    to_account_id=f"acc_cash_{suffix}",
                    destination_type="cash_withdrawal",
                    amount_paise=to_cash,
                    occurred_at=now + timedelta(minutes=10),
                    transaction_reference=f"CUSTOM-{suffix.upper()}-3",
                    metadata_json=json.dumps({"channel": "Cash exit (synthetic)"}),
                )
            ) if to_cash > 0 else None
            db.flush()

    trace_result = run_trace_for_case(db, case, payload.attribution_policy)
    recs = build_hold_recommendations(trace_result)
    for rec in recs:
        db.add(
            Hold(
                id=f"hold_{case_id}_{rec['account_id']}",
                case_id=case_id,
                account_id=rec["account_id"],
                proposed_amount_paise=rec["proposed_amount_paise"],
                account_total_balance_paise=rec["account_total_balance_paise"],
                unattributed_balance_paise=rec["unattributed_balance_paise"],
                reasons_json=json.dumps(rec["reasons"]),
                supporting_tx_ids_json=json.dumps(rec["supporting_tx_ids"]),
                known_facts_json=json.dumps(rec["known_facts"]),
                uncertainties_json=json.dumps(rec["uncertainties"]),
                status="proposed",
                created_at=now,
                updated_at=now,
            )
        )

    append_ledger_entry(
        db,
        case_id=case_id,
        action="case_opened",
        actor_label="user_demo",
        created_at=now,
        payload={
            "case_id": case_id,
            "disputed_amount_paise": case.disputed_amount_paise,
            "attribution_policy": case.attribution_policy,
            "related_check_id": case.related_check_id,
            "synthetic_sample_hops": payload.include_sample_hops,
        },
    )
    if payload.include_sample_hops:
        append_ledger_entry(
            db,
            case_id=case_id,
            action="money_traced",
            actor_label="tracing_engine",
            created_at=now + timedelta(seconds=1),
            payload={
                "policy": trace_result["policy"],
                "retained_in_accounts_paise": trace_result["retained_in_accounts_paise"],
                "withdrawn_cash_paise": trace_result["withdrawn_cash_paise"],
                "unresolved_paise": trace_result["unresolved_paise"],
                "total_accounted_paise": trace_result["total_accounted_paise"],
            },
        )
    db.commit()
    return _serialize_case(case, db)


@router.get("/cases/{case_id}")
def get_case(case_id: str, db: Session = Depends(get_db)) -> dict:
    case = _get_case_or_404(db, case_id)
    return _serialize_case(case, db)


@router.get("/cases/{case_id}/trail")
def get_case_trail(
    case_id: str,
    policy: Literal["fifo", "pro_rata"] | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    case = _get_case_or_404(db, case_id)
    trace = run_trace_for_case(db, case, policy)
    return trace


@router.get("/cases/{case_id}/holds")
def get_case_holds(case_id: str, db: Session = Depends(get_db)) -> dict:
    case = _get_case_or_404(db, case_id)
    rows = db.execute(select(Hold).where(Hold.case_id == case_id)).scalars().all()
    acc_ids = {r.account_id for r in rows}
    accounts = {
        a.id: a
        for a in db.execute(select(Account).where(Account.id.in_(acc_ids))).scalars().all()
    } if acc_ids else {}
    serialized = [_serialize_hold(row, accounts.get(row.account_id)) for row in rows]
    serialized.sort(
        key=lambda item: (
            0 if "ravi" in item["account_id"].lower() else 1,
            -item["proposed_amount_paise"],
            item["account_id"],
        )
    )
    return {
        "case_id": case.id,
        "holds": serialized,
        "disclaimer": (
            "Recommendations are simulated review proposals only. No real bank is contacted "
            "and no real funds are frozen."
        ),
    }


@router.get("/cases/{case_id}/complaint-draft")
def get_complaint_draft(case_id: str, db: Session = Depends(get_db)) -> dict:
    case = _get_case_or_404(db, case_id)
    victim = db.get(Account, case.victim_account_id)
    trace = run_trace_for_case(db, case)
    hold_rows = db.execute(select(Hold).where(Hold.case_id == case_id)).scalars().all()
    acc_ids = {r.account_id for r in hold_rows}
    accounts = {
        a.id: a
        for a in db.execute(select(Account).where(Account.id.in_(acc_ids))).scalars().all()
    } if acc_ids else {}
    holds = [_serialize_hold(r, accounts.get(r.account_id)) for r in hold_rows]
    return generate_complaint_draft(
        case_id=case.id,
        title=case.title,
        victim_name=victim.holder_name if victim else case.victim_account_id,
        trace_result=trace,
        holds=holds,
    )


@router.get("/cases/{case_id}/account-risk")
def get_account_risk(case_id: str, db: Session = Depends(get_db)) -> dict:
    case = _get_case_or_404(db, case_id)
    trace = run_trace_for_case(db, case)
    results = []
    for node in trace["nodes"]:
        if node["account_type"] in ("victim", "cash_withdrawal", "external_exit", "unknown"):
            continue
        acc = db.get(Account, node["account_id"])
        meta = json.loads(acc.metadata_json or "{}") if acc else {}
        total_in = node["total_in_paise"]
        pass_through = (node["total_out_paise"] / total_in) if total_in > 0 else 0.0
        score = score_account_behavior(
            account_id=node["account_id"],
            account_age_days=float(meta.get("account_age_days", 180)),
            median_exit_hours=float(meta.get("median_exit_hours", 48.0)),
            distinct_unrelated_senders=int(meta.get("distinct_unrelated_senders", 3)),
            pass_through_ratio=pass_through,
        )
        score["account_label"] = node["account_label"]
        results.append(score)
    return {
        "case_id": case.id,
        "accounts": results,
        "separation_note": (
            "Account-level synthetic demo scoring is completely separate from message-risk "
            "checking and is NOT proof of criminal activity."
        ),
    }


@router.get("/cases/{case_id}/ledger")
def get_case_ledger(case_id: str, db: Session = Depends(get_db)) -> dict:
    _get_case_or_404(db, case_id)
    rows = db.execute(
        select(LedgerEntry)
        .where(LedgerEntry.case_id == case_id)
        .order_by(LedgerEntry.sequence_number.asc())
    ).scalars().all()
    return {
        "case_id": case_id,
        "entries": [
            {
                "id": row.id,
                "case_id": row.case_id,
                "sequence_number": row.sequence_number,
                "action": row.action,
                "actor_label": row.actor_label,
                "payload": json.loads(row.canonical_payload),
                "canonical_payload": row.canonical_payload,
                "previous_hash": row.previous_hash,
                "current_hash": row.current_hash,
                "created_at": to_utc_iso(row.created_at),
            }
            for row in rows
        ],
        "chain_type": "sha256_hash_chained_audit_log",
        "not_a_blockchain": True,
    }


@router.get("/cases/{case_id}/verify")
def verify_case_ledger(case_id: str, db: Session = Depends(get_db)) -> dict:
    _get_case_or_404(db, case_id)
    rows = db.execute(
        select(LedgerEntry)
        .where(LedgerEntry.case_id == case_id)
        .order_by(LedgerEntry.sequence_number.asc())
    ).scalars().all()
    views = [ledger_entry_to_view(row) for row in rows]
    res = verify_chain(views)
    return {
        "case_id": case_id,
        "is_valid": res.is_valid,
        "checked_count": res.checked_count,
        "algorithm": res.algorithm,
        "serialization_spec": res.serialization_spec,
        "headline": res.headline,
        "explanation": res.explanation,
        "limitations_note": res.limitations_note,
        "first_invalid_entry_id": res.first_invalid_entry_id,
        "first_invalid_sequence": res.first_invalid_sequence,
        "failure_reason": res.failure_reason,
        "entry_statuses": res.entry_statuses,
    }


@router.post("/cases/{case_id}/verify/tamper-demo")
def run_tamper_demo(case_id: str, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    if not settings.enable_tamper_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tamper demonstration endpoint is disabled in this environment.",
        )
    _get_case_or_404(db, case_id)
    rows = db.execute(
        select(LedgerEntry)
        .where(LedgerEntry.case_id == case_id)
        .order_by(LedgerEntry.sequence_number.asc())
    ).scalars().all()
    if not rows:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No ledger entries to demonstrate.")
    views = [ledger_entry_to_view(row) for row in rows]
    return build_disposable_tamper_demo(views)
