"""Deterministic synthetic seed data and append-only ledger helpers."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.entities import Account, Case, CheckRecord, Hold, LedgerEntry, Transaction
from app.services.audit_chain import (
    GENESIS_HASH,
    AuditRecordView,
    canonical_serialize,
    compute_entry_hash,
)
from app.services.hold_recommendations import build_hold_recommendations
from app.services.risk_scoring import analyze_input
from app.services.tracing import (
    AccountSnapshot,
    DisputedClaim,
    PolicyName,
    TransactionRecord,
    trace_case_funds,
)


def to_utc_iso(dt: datetime) -> str:
    """Serialize datetimes deterministically in UTC across SQLite and PostgreSQL."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    # Use microsecond=0 normalized Z/offset format so SQLite roundtrips match identically.
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def ledger_entry_to_view(entry: LedgerEntry) -> AuditRecordView:
    return AuditRecordView(
        id=entry.id,
        case_id=entry.case_id,
        sequence_number=entry.sequence_number,
        action=entry.action,
        actor_label=entry.actor_label,
        canonical_payload=entry.canonical_payload,
        previous_hash=entry.previous_hash,
        current_hash=entry.current_hash,
        created_at_iso=to_utc_iso(entry.created_at),
    )


def append_ledger_entry(
    db: Session,
    *,
    case_id: str,
    action: str,
    payload: dict[str, Any],
    actor_label: str = "system_demo",
    created_at: datetime | None = None,
    entry_id: str | None = None,
) -> LedgerEntry:
    """Append a tamper-evident hash-chained ledger record for a case."""
    last_entry = db.execute(
        select(LedgerEntry)
        .where(LedgerEntry.case_id == case_id)
        .order_by(LedgerEntry.sequence_number.desc())
        .limit(1)
    ).scalar_one_or_none()

    next_seq = 1 if last_entry is None else last_entry.sequence_number + 1
    prev_hash = GENESIS_HASH if last_entry is None else last_entry.current_hash

    ts = (created_at or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(microsecond=0)
    ts_iso = to_utc_iso(ts)
    canon = canonical_serialize(payload)
    curr_hash = compute_entry_hash(
        previous_hash=prev_hash,
        case_id=case_id,
        sequence_number=next_seq,
        action=action,
        actor_label=actor_label,
        created_at_iso=ts_iso,
        canonical_payload=canon,
    )

    row = LedgerEntry(
        id=entry_id or f"led_{case_id}_{next_seq:03d}_{uuid.uuid4().hex[:6]}",
        case_id=case_id,
        sequence_number=next_seq,
        action=action,
        actor_label=actor_label,
        canonical_payload=canon,
        previous_hash=prev_hash,
        current_hash=curr_hash,
        created_at=ts,
    )
    db.add(row)
    db.flush()
    return row


def run_trace_for_case(db: Session, case: Case, policy_name: PolicyName | None = None) -> dict[str, Any]:
    """Run the exact-paise tracing engine over persisted synthetic DB rows for a case."""
    policy: PolicyName = policy_name or case.attribution_policy  # type: ignore[assignment]
    tx_rows = db.execute(
        select(Transaction)
        .where(Transaction.case_id == case.id)
        .order_by(Transaction.occurred_at.asc(), Transaction.transaction_reference.asc(), Transaction.id.asc())
    ).scalars().all()

    account_ids = {case.victim_account_id}
    for tx in tx_rows:
        account_ids.add(tx.from_account_id)
        if tx.to_account_id:
            account_ids.add(tx.to_account_id)

    acc_rows = db.execute(select(Account).where(Account.id.in_(account_ids))).scalars().all()
    accounts = [
        AccountSnapshot(
            id=row.id,
            holder_name=row.holder_name,
            account_label=row.account_label,
            account_type=row.account_type,
            opening_balance_paise=int(row.opening_balance_paise),
            is_hold_eligible=bool(row.is_hold_eligible),
        )
        for row in acc_rows
    ]
    txs = [
        TransactionRecord(
            id=row.id,
            from_account_id=row.from_account_id,
            to_account_id=row.to_account_id,
            amount_paise=int(row.amount_paise),
            occurred_at=row.occurred_at,
            transaction_reference=row.transaction_reference,
            destination_type=row.destination_type,
            case_id=row.case_id,
            metadata=json.loads(row.metadata_json or "{}"),
        )
        for row in tx_rows
    ]

    origin_tx_id = tx_rows[0].id if tx_rows and tx_rows[0].from_account_id == case.victim_account_id else None
    claim = DisputedClaim(
        case_id=case.id,
        victim_account_id=case.victim_account_id,
        disputed_amount_paise=int(case.disputed_amount_paise),
        origin_transaction_id=origin_tx_id,
    )
    return trace_case_funds(
        primary_claim=claim,
        accounts=accounts,
        transactions=txs,
        policy_name=policy,
    )


def seed_demo_data(db: Session, *, force_reset: bool = False) -> dict[str, Any]:
    """Idempotently seed deterministic synthetic demo cases, accounts, holds, and audit logs."""
    existing_cases = db.execute(select(func.count(Case.id))).scalar_one()
    if existing_cases > 0 and not force_reset:
        return {"seeded": False, "reason": "Database already contains demo data."}

    if force_reset:
        db.execute(delete(LedgerEntry))
        db.execute(delete(Hold))
        db.execute(delete(Transaction))
        db.execute(delete(Case))
        db.execute(delete(CheckRecord))
        db.execute(delete(Account))
        db.flush()

    base_ts = datetime(2026, 12, 31, 9, 0, 0, tzinfo=timezone.utc)

    # 1. Seed sample suspicious check linked to Asha's synthetic case.
    sample_msg = "Pay ₹10,000 now or your electricity is cut tonight!"
    analysis = analyze_input(sample_msg, "message")
    check_row = CheckRecord(
        id="chk_demo_electricity",
        input_kind=analysis["input_kind"],
        input_sha256=analysis["input_sha256"],
        input_preview=analysis["input_preview"],
        input_length=analysis["input_length"],
        score=analysis["score"],
        verdict=analysis["verdict"],
        verdict_label=analysis["verdict_label"],
        reasons_json=json.dumps(analysis["reasons"]),
        next_action=analysis["next_action"],
        demo_status="synthetic_demo",
        created_at=datetime(2026, 12, 31, 8, 55, 0, tzinfo=timezone.utc),
    )
    db.add(check_row)

    # 2. Seed primary required synthetic accounts (Asha -> A -> B -> Ravi / Cash).
    accounts = [
        Account(
            id="acc_asha",
            holder_name="Asha (Demo Victim)",
            account_label="Asha",
            account_type="victim",
            opening_balance_paise=1_000_000,  # ₹10,000
            is_hold_eligible=False,
            metadata_json=json.dumps(
                {
                    "role_note": "Synthetic reporter account for demo scenario.",
                    "account_age_days": 940,
                    "median_exit_hours": 120.0,
                    "distinct_unrelated_senders": 3,
                }
            ),
            created_at=base_ts,
        ),
        Account(
            id="acc_a",
            holder_name="Account A (Synthetic Intermediary)",
            account_label="Account A",
            account_type="intermediary",
            opening_balance_paise=0,  # ₹0
            is_hold_eligible=True,
            metadata_json=json.dumps(
                {
                    "role_note": "First hop intermediary account (starts at ₹0 for demo).",
                    "account_age_days": 14,
                    "median_exit_hours": 0.13,
                    "distinct_unrelated_senders": 11,
                }
            ),
            created_at=base_ts,
        ),
        Account(
            id="acc_b",
            holder_name="Account B (Synthetic Pass-Through)",
            account_label="Account B",
            account_type="intermediary",
            opening_balance_paise=0,  # ₹0
            is_hold_eligible=True,
            metadata_json=json.dumps(
                {
                    "role_note": "Second hop pass-through account (starts at ₹0, sends all ₹9,000 out).",
                    "account_age_days": 9,
                    "median_exit_hours": 0.18,
                    "distinct_unrelated_senders": 15,
                }
            ),
            created_at=base_ts,
        ),
        Account(
            id="acc_ravi",
            holder_name="Ravi (Synthetic Shopkeeper)",
            account_label="Ravi",
            account_type="recipient",
            opening_balance_paise=4_800_000,  # ₹48,000 before receiving ₹2,000 -> ₹50,000 total
            is_hold_eligible=True,
            metadata_json=json.dumps(
                {
                    "role_note": "Illustrative innocent merchant who had ₹48,000 prior balance.",
                    "account_age_days": 860,
                    "median_exit_hours": 96.0,
                    "distinct_unrelated_senders": 4,
                }
            ),
            created_at=base_ts,
        ),
        Account(
            id="acc_cash",
            holder_name="Cash Withdrawal (External Exit)",
            account_label="Cash",
            account_type="cash_withdrawal",
            opening_balance_paise=0,
            is_hold_eligible=False,
            metadata_json=json.dumps(
                {
                    "role_note": "External ATM/cash exit — cannot be held inside a recipient bank account.",
                }
            ),
            created_at=base_ts,
        ),
        # Secondary synthetic case accounts (isolated from Asha's scenario)
        Account(
            id="acc_meera",
            holder_name="Meera (Demo Reporter)",
            account_label="Meera",
            account_type="victim",
            opening_balance_paise=500_000,  # ₹5,000
            is_hold_eligible=False,
            metadata_json=json.dumps({"role_note": "Secondary demo scenario with missing destination data."}),
            created_at=base_ts,
        ),
        Account(
            id="acc_x",
            holder_name="Account X (Synthetic Relay)",
            account_label="Account X",
            account_type="intermediary",
            opening_balance_paise=0,
            is_hold_eligible=True,
            metadata_json=json.dumps(
                {
                    "account_age_days": 28,
                    "median_exit_hours": 1.5,
                    "distinct_unrelated_senders": 9,
                }
            ),
            created_at=base_ts,
        ),
        Account(
            id="acc_kiran",
            holder_name="Kiran Store (Synthetic Recipient)",
            account_label="Kiran Store",
            account_type="recipient",
            opening_balance_paise=1_200_000,  # ₹12,000 prior balance
            is_hold_eligible=True,
            metadata_json=json.dumps(
                {
                    "account_age_days": 620,
                    "median_exit_hours": 72.0,
                    "distinct_unrelated_senders": 5,
                }
            ),
            created_at=base_ts,
        ),
    ]
    db.add_all(accounts)
    db.flush()

    # 3. Primary case: Asha ₹10,000 electricity scam demo
    case_asha = Case(
        id="case_asha_001",
        title="Electricity message — Asha ₹10,000",
        summary=(
            "Synthetic demo: Asha sent ₹10,000 after an urgent electricity-cutoff message. "
            "₹9,000 moved through Account B (₹2,000 to Ravi who had ₹48,000; ₹7,000 withdrawn as cash)."
        ),
        victim_account_id="acc_asha",
        disputed_amount_paise=1_000_000,
        status="traced",
        attribution_policy="fifo",
        related_check_id=check_row.id,
        demo_status="synthetic_demo",
        created_at=base_ts,
        updated_at=datetime(2026, 12, 31, 9, 25, 0, tzinfo=timezone.utc),
    )
    db.add(case_asha)

    asha_txs = [
        Transaction(
            id="tx_asha_001",
            case_id=case_asha.id,
            from_account_id="acc_asha",
            to_account_id="acc_a",
            destination_type="account",
            amount_paise=1_000_000,  # ₹10,000
            occurred_at=datetime(2026, 12, 31, 9, 0, 0, tzinfo=timezone.utc),
            transaction_reference="DEMO-TXN-1001",
            metadata_json=json.dumps({"channel": "UPI (synthetic)", "note": "Electricity threat payment"}),
        ),
        Transaction(
            id="tx_asha_002",
            case_id=case_asha.id,
            from_account_id="acc_a",
            to_account_id="acc_b",
            destination_type="account",
            amount_paise=900_000,  # ₹9,000
            occurred_at=datetime(2026, 12, 31, 9, 8, 0, tzinfo=timezone.utc),
            transaction_reference="DEMO-TXN-1002",
            metadata_json=json.dumps({"channel": "IMPS (synthetic)", "note": "Partial onward transfer (₹1,000 remains)"}),
        ),
        Transaction(
            id="tx_asha_003",
            case_id=case_asha.id,
            from_account_id="acc_b",
            to_account_id="acc_ravi",
            destination_type="account",
            amount_paise=200_000,  # ₹2,000
            occurred_at=datetime(2026, 12, 31, 9, 15, 0, tzinfo=timezone.utc),
            transaction_reference="DEMO-TXN-1003",
            metadata_json=json.dumps({"channel": "UPI (synthetic)", "note": "Payment for goods at Ravi's shop"}),
        ),
        Transaction(
            id="tx_asha_004",
            case_id=case_asha.id,
            from_account_id="acc_b",
            to_account_id="acc_cash",
            destination_type="cash_withdrawal",
            amount_paise=700_000,  # ₹7,000
            occurred_at=datetime(2026, 12, 31, 9, 20, 0, tzinfo=timezone.utc),
            transaction_reference="DEMO-TXN-1004",
            metadata_json=json.dumps({"channel": "ATM Cash (synthetic)", "note": "External cash withdrawal"}),
        ),
    ]
    db.add_all(asha_txs)
    db.flush()

    asha_trace = run_trace_for_case(db, case_asha, "fifo")
    asha_recs = build_hold_recommendations(asha_trace)
    for rec in asha_recs:
        db.add(
            Hold(
                id=f"hold_{case_asha.id}_{rec['account_id']}",
                case_id=case_asha.id,
                account_id=rec["account_id"],
                proposed_amount_paise=rec["proposed_amount_paise"],
                account_total_balance_paise=rec["account_total_balance_paise"],
                unattributed_balance_paise=rec["unattributed_balance_paise"],
                reasons_json=json.dumps(rec["reasons"]),
                supporting_tx_ids_json=json.dumps(rec["supporting_tx_ids"]),
                known_facts_json=json.dumps(rec["known_facts"]),
                uncertainties_json=json.dumps(rec["uncertainties"]),
                status="proposed",
                created_at=datetime(2026, 12, 31, 9, 22, 0, tzinfo=timezone.utc),
                updated_at=datetime(2026, 12, 31, 9, 22, 0, tzinfo=timezone.utc),
            )
        )
    db.flush()

    append_ledger_entry(
        db,
        case_id=case_asha.id,
        action="message_checked",
        actor_label="asha_demo",
        created_at=datetime(2026, 12, 31, 8, 56, 0, tzinfo=timezone.utc),
        payload={
            "check_id": check_row.id,
            "input_sha256": check_row.input_sha256,
            "score": check_row.score,
            "verdict": check_row.verdict,
        },
        entry_id="led_case_asha_001_001",
    )
    append_ledger_entry(
        db,
        case_id=case_asha.id,
        action="case_opened",
        actor_label="system_demo",
        created_at=datetime(2026, 12, 31, 9, 1, 0, tzinfo=timezone.utc),
        payload={
            "case_id": case_asha.id,
            "victim_account_id": case_asha.victim_account_id,
            "disputed_amount_paise": case_asha.disputed_amount_paise,
            "attribution_policy": case_asha.attribution_policy,
        },
        entry_id="led_case_asha_001_002",
    )
    append_ledger_entry(
        db,
        case_id=case_asha.id,
        action="money_traced",
        actor_label="tracing_engine",
        created_at=datetime(2026, 12, 31, 9, 21, 0, tzinfo=timezone.utc),
        payload={
            "policy": asha_trace["policy"],
            "tx_count": len(asha_trace["edges"]),
            "max_hop": asha_trace["max_hop"],
            "retained_in_accounts_paise": asha_trace["retained_in_accounts_paise"],
            "withdrawn_cash_paise": asha_trace["withdrawn_cash_paise"],
            "unresolved_paise": asha_trace["unresolved_paise"],
            "total_accounted_paise": asha_trace["total_accounted_paise"],
        },
        entry_id="led_case_asha_001_003",
    )
    append_ledger_entry(
        db,
        case_id=case_asha.id,
        action="hold_proposed",
        actor_label="recommendation_engine",
        created_at=datetime(2026, 12, 31, 9, 22, 0, tzinfo=timezone.utc),
        payload={
            "proposals": [
                {
                    "account_id": rec["account_id"],
                    "proposed_amount_paise": rec["proposed_amount_paise"],
                    "account_total_balance_paise": rec["account_total_balance_paise"],
                }
                for rec in asha_recs
            ],
            "note": "Proposals require explicit human approval. No real funds are frozen.",
        },
        entry_id="led_case_asha_001_004",
    )

    # 4. Secondary case: Meera ₹5,000 showing unresolved missing destination explicitly
    case_meera = Case(
        id="case_meera_002",
        title="Incomplete trail — Meera ₹5,000",
        summary=(
            "Secondary synthetic demo showing honest uncertainty: ₹3,000 traced to Kiran Store "
            "(₹12,000 prior balance), while ₹2,000 went to a missing destination record."
        ),
        victim_account_id="acc_meera",
        disputed_amount_paise=500_000,
        status="traced",
        attribution_policy="fifo",
        demo_status="synthetic_demo",
        created_at=datetime(2026, 12, 31, 10, 0, 0, tzinfo=timezone.utc),
        updated_at=datetime(2026, 12, 31, 10, 15, 0, tzinfo=timezone.utc),
    )
    db.add(case_meera)

    meera_txs = [
        Transaction(
            id="tx_meera_001",
            case_id=case_meera.id,
            from_account_id="acc_meera",
            to_account_id="acc_x",
            destination_type="account",
            amount_paise=500_000,
            occurred_at=datetime(2026, 12, 31, 10, 0, 0, tzinfo=timezone.utc),
            transaction_reference="DEMO-TXN-2001",
            metadata_json=json.dumps({"channel": "UPI (synthetic)"}),
        ),
        Transaction(
            id="tx_meera_002",
            case_id=case_meera.id,
            from_account_id="acc_x",
            to_account_id="acc_kiran",
            destination_type="account",
            amount_paise=300_000,
            occurred_at=datetime(2026, 12, 31, 10, 6, 0, tzinfo=timezone.utc),
            transaction_reference="DEMO-TXN-2002",
            metadata_json=json.dumps({"channel": "UPI (synthetic)", "note": "Retail payment"}),
        ),
        Transaction(
            id="tx_meera_003",
            case_id=case_meera.id,
            from_account_id="acc_x",
            to_account_id=None,
            destination_type="unknown",
            amount_paise=200_000,
            occurred_at=datetime(2026, 12, 31, 10, 12, 0, tzinfo=timezone.utc),
            transaction_reference="DEMO-TXN-2003",
            metadata_json=json.dumps({"channel": "Unknown external rail (synthetic)", "note": "Missing bank record"}),
        ),
    ]
    db.add_all(meera_txs)
    db.flush()

    meera_trace = run_trace_for_case(db, case_meera, "fifo")
    meera_recs = build_hold_recommendations(meera_trace)
    for rec in meera_recs:
        db.add(
            Hold(
                id=f"hold_{case_meera.id}_{rec['account_id']}",
                case_id=case_meera.id,
                account_id=rec["account_id"],
                proposed_amount_paise=rec["proposed_amount_paise"],
                account_total_balance_paise=rec["account_total_balance_paise"],
                unattributed_balance_paise=rec["unattributed_balance_paise"],
                reasons_json=json.dumps(rec["reasons"]),
                supporting_tx_ids_json=json.dumps(rec["supporting_tx_ids"]),
                known_facts_json=json.dumps(rec["known_facts"]),
                uncertainties_json=json.dumps(rec["uncertainties"]),
                status="proposed",
                created_at=datetime(2026, 12, 31, 10, 14, 0, tzinfo=timezone.utc),
                updated_at=datetime(2026, 12, 31, 10, 14, 0, tzinfo=timezone.utc),
            )
        )
    db.flush()

    append_ledger_entry(
        db,
        case_id=case_meera.id,
        action="case_opened",
        actor_label="system_demo",
        created_at=datetime(2026, 12, 31, 10, 1, 0, tzinfo=timezone.utc),
        payload={
            "case_id": case_meera.id,
            "victim_account_id": case_meera.victim_account_id,
            "disputed_amount_paise": case_meera.disputed_amount_paise,
            "attribution_policy": case_meera.attribution_policy,
        },
        entry_id="led_case_meera_002_001",
    )
    append_ledger_entry(
        db,
        case_id=case_meera.id,
        action="money_traced",
        actor_label="tracing_engine",
        created_at=datetime(2026, 12, 31, 10, 13, 0, tzinfo=timezone.utc),
        payload={
            "policy": meera_trace["policy"],
            "tx_count": len(meera_trace["edges"]),
            "retained_in_accounts_paise": meera_trace["retained_in_accounts_paise"],
            "withdrawn_cash_paise": meera_trace["withdrawn_cash_paise"],
            "unresolved_paise": meera_trace["unresolved_paise"],
            "total_accounted_paise": meera_trace["total_accounted_paise"],
        },
        entry_id="led_case_meera_002_002",
    )
    append_ledger_entry(
        db,
        case_id=case_meera.id,
        action="hold_proposed",
        actor_label="recommendation_engine",
        created_at=datetime(2026, 12, 31, 10, 14, 0, tzinfo=timezone.utc),
        payload={
            "proposals": [
                {
                    "account_id": rec["account_id"],
                    "proposed_amount_paise": rec["proposed_amount_paise"],
                }
                for rec in meera_recs
            ],
        },
        entry_id="led_case_meera_002_003",
    )

    db.commit()
    return {
        "seeded": True,
        "cases": [case_asha.id, case_meera.id],
        "default_case_id": case_asha.id,
    }
