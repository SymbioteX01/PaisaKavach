"""Unit tests for proportionate hold recommendations."""

from datetime import datetime, timezone

from app.services.hold_recommendations import build_hold_recommendations
from app.services.tracing import AccountSnapshot, DisputedClaim, TransactionRecord, trace_case_funds


def test_ravi_hold_excludes_unrelated_48000():
    t0 = datetime(2026, 12, 31, 9, 0, tzinfo=timezone.utc)
    t1 = datetime(2026, 12, 31, 9, 5, tzinfo=timezone.utc)
    t2 = datetime(2026, 12, 31, 9, 10, tzinfo=timezone.utc)
    t3 = datetime(2026, 12, 31, 9, 15, tzinfo=timezone.utc)
    trace = trace_case_funds(
        primary_claim=DisputedClaim("case_asha_001", "acc_asha", 1_000_000, "tx1"),
        accounts=[
            AccountSnapshot("acc_asha", "Asha", "Asha", "victim", 1_000_000, False),
            AccountSnapshot("acc_a", "Account A", "Account A", "intermediary", 0, True),
            AccountSnapshot("acc_b", "Account B", "Account B", "intermediary", 0, True),
            AccountSnapshot("acc_ravi", "Ravi", "Ravi", "recipient", 4_800_000, True),
            AccountSnapshot("acc_cash", "Cash", "Cash", "cash_withdrawal", 0, False),
        ],
        transactions=[
            TransactionRecord("tx1", "acc_asha", "acc_a", 1_000_000, t0, "R1", case_id="case_asha_001"),
            TransactionRecord("tx2", "acc_a", "acc_b", 900_000, t1, "R2", case_id="case_asha_001"),
            TransactionRecord("tx3", "acc_b", "acc_ravi", 200_000, t2, "R3", case_id="case_asha_001"),
            TransactionRecord("tx4", "acc_b", "acc_cash", 700_000, t3, "R4", "cash_withdrawal", case_id="case_asha_001"),
        ],
    )
    recs = build_hold_recommendations(trace)
    account_ids = {r["account_id"] for r in recs}
    assert account_ids == {"acc_ravi", "acc_a"}
    ravi_rec = next(r for r in recs if r["account_id"] == "acc_ravi")
    assert ravi_rec["proposed_amount_paise"] == 200_000
    assert ravi_rec["account_total_balance_paise"] == 5_000_000
    assert ravi_rec["unattributed_balance_paise"] == 4_800_000
    assert recs[0]["account_id"] == "acc_ravi"
