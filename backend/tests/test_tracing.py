"""Comprehensive unit tests for exact-paise money tracing engine."""

from datetime import datetime, timezone

from app.services.tracing import AccountSnapshot, DisputedClaim, TransactionRecord, trace_case_funds

T0 = datetime(2026, 12, 31, 9, 0, tzinfo=timezone.utc)
T1 = datetime(2026, 12, 31, 9, 5, tzinfo=timezone.utc)
T2 = datetime(2026, 12, 31, 9, 10, tzinfo=timezone.utc)
T3 = datetime(2026, 12, 31, 9, 15, tzinfo=timezone.utc)


def _node(result: dict, account_id: str) -> dict:
    return next(n for n in result["nodes"] if n["account_id"] == account_id)


def test_exact_asha_10000_scenario():
    accounts = [
        AccountSnapshot("asha", "Asha", "Asha", "victim", 1_000_000, False),
        AccountSnapshot("a", "Account A", "A", "intermediary", 0, True),
        AccountSnapshot("b", "Account B", "B", "intermediary", 0, True),
        AccountSnapshot("ravi", "Ravi", "Ravi", "recipient", 4_800_000, True),
        AccountSnapshot("cash", "Cash", "Cash", "cash_withdrawal", 0, False),
    ]
    txs = [
        TransactionRecord("tx1", "asha", "a", 1_000_000, T0, "REF-1", case_id="c1"),
        TransactionRecord("tx2", "a", "b", 900_000, T1, "REF-2", case_id="c1"),
        TransactionRecord("tx3", "b", "ravi", 200_000, T2, "REF-3", case_id="c1"),
        TransactionRecord("tx4", "b", "cash", 700_000, T3, "REF-4", "cash_withdrawal", case_id="c1"),
    ]
    res = trace_case_funds(
        primary_claim=DisputedClaim("c1", "asha", 1_000_000, "tx1"),
        accounts=accounts,
        transactions=txs,
    )
    assert res["disputed_amount_paise"] == 1_000_000
    assert res["retained_in_accounts_paise"] == 300_000  # ₹1,000 + ₹2,000
    assert res["withdrawn_cash_paise"] == 700_000  # ₹7,000
    assert res["unresolved_paise"] == 0
    assert res["total_accounted_paise"] == 1_000_000
    assert _node(res, "a")["attributed_retained_paise"] == 100_000
    assert _node(res, "b")["attributed_retained_paise"] == 0
    ravi = _node(res, "ravi")
    assert ravi["closing_balance_paise"] == 5_000_000
    assert ravi["attributed_retained_paise"] == 200_000
    assert ravi["unrelated_balance_paise"] == 4_800_000
    assert ravi["proposed_hold_paise"] == 200_000
    cash = _node(res, "cash")
    assert cash["attributed_retained_paise"] == 700_000
    assert cash["proposed_hold_paise"] == 0
    assert not cash["is_hold_eligible"]


def test_partial_transfer_and_source_remainder():
    accounts = [
        AccountSnapshot("v", "Victim", "V", "victim", 1_000_000, False),
        AccountSnapshot("a", "Account A", "A", "intermediary", 0, True),
    ]
    txs = [TransactionRecord("tx1", "v", "a", 400_000, T0, "REF-1", case_id="c1")]
    res = trace_case_funds(
        primary_claim=DisputedClaim("c1", "v", 1_000_000, "tx1"),
        accounts=accounts,
        transactions=txs,
    )
    assert res["retained_in_accounts_paise"] == 400_000
    assert res["untraced_at_source_paise"] == 600_000
    assert res["unresolved_paise"] == 600_000
    assert res["total_accounted_paise"] == 1_000_000
    assert res["status"] == "partial_unresolved"


def test_missing_destination_and_missing_account_directory():
    accounts = [AccountSnapshot("v", "Victim", "V", "victim", 500_000, False)]
    txs = [
        TransactionRecord("tx1", "v", "ghost_acc", 500_000, T0, "REF-1", case_id="c1"),
        TransactionRecord("tx2", "ghost_acc", None, 200_000, T1, "REF-2", "unknown", case_id="c1"),
    ]
    res = trace_case_funds(
        primary_claim=DisputedClaim("c1", "v", 500_000, "tx1"),
        accounts=accounts,
        transactions=txs,
    )
    assert res["unresolved_paise"] == 500_000
    assert res["total_accounted_paise"] == 500_000
    assert len(res["warnings"]) >= 2


def test_insufficient_balance_does_not_fabricate_money():
    accounts = [
        AccountSnapshot("v", "Victim", "V", "victim", 0, False),
        AccountSnapshot("a", "A", "A", "intermediary", 0, True),
        AccountSnapshot("b", "B", "B", "recipient", 0, True),
    ]
    txs = [
        TransactionRecord("tx1", "v", "a", 500_000, T0, "REF-1", case_id="c1"),
        # Account A attempts to send more than received; surplus must NOT become tainted.
        TransactionRecord("tx2", "a", "b", 800_000, T1, "REF-2", case_id="c1"),
    ]
    res = trace_case_funds(
        primary_claim=DisputedClaim("c1", "v", 500_000, "tx1"),
        accounts=accounts,
        transactions=txs,
    )
    assert _node(res, "b")["attributed_retained_paise"] == 500_000
    assert _node(res, "a")["shortfall_paise"] == 300_000
    assert res["total_accounted_paise"] == 500_000


def test_duplicate_transaction_ids_deduplicated():
    accounts = [
        AccountSnapshot("v", "Victim", "V", "victim", 500_000, False),
        AccountSnapshot("a", "A", "A", "recipient", 0, True),
    ]
    txs = [
        TransactionRecord("dup1", "v", "a", 500_000, T0, "REF-1", case_id="c1"),
        TransactionRecord("dup1", "v", "a", 500_000, T0, "REF-1", case_id="c1"),
    ]
    res = trace_case_funds(
        primary_claim=DisputedClaim("c1", "v", 500_000, "dup1"),
        accounts=accounts,
        transactions=txs,
    )
    assert len(res["edges"]) == 1
    assert res["total_accounted_paise"] == 500_000
    assert any("Duplicate transaction ID" in w for w in res["warnings"])


def test_equal_timestamps_deterministic_tie_breaking():
    accounts = [
        AccountSnapshot("v", "Victim", "V", "victim", 1_000_000, False),
        AccountSnapshot("a", "A", "A", "intermediary", 0, True),
        AccountSnapshot("b", "B", "B", "recipient", 0, True),
        AccountSnapshot("c", "C", "C", "recipient", 0, True),
    ]
    # Identical timestamps T1; REF-A sorts before REF-B, so FIFO sends tainted ₹6k to B and ₹4k to C.
    txs = [
        TransactionRecord("tx1", "v", "a", 1_000_000, T0, "REF-0", case_id="c1"),
        TransactionRecord("tx3", "a", "c", 400_000, T1, "REF-B", case_id="c1"),
        TransactionRecord("tx2", "a", "b", 600_000, T1, "REF-A", case_id="c1"),
    ]
    res1 = trace_case_funds(
        primary_claim=DisputedClaim("c1", "v", 1_000_000, "tx1"),
        accounts=accounts,
        transactions=txs,
    )
    res2 = trace_case_funds(
        primary_claim=DisputedClaim("c1", "v", 1_000_000, "tx1"),
        accounts=accounts,
        transactions=list(reversed(txs)),
    )
    assert res1["nodes"] == res2["nodes"]
    assert res1["total_accounted_paise"] == 1_000_000


def test_cycle_prevents_infinite_loop_and_double_counting():
    accounts = [
        AccountSnapshot("v", "Victim", "V", "victim", 1_000_000, False),
        AccountSnapshot("a", "A", "A", "intermediary", 0, True),
        AccountSnapshot("b", "B", "B", "intermediary", 0, True),
    ]
    txs = [
        TransactionRecord("tx1", "v", "a", 1_000_000, T0, "REF-1", case_id="c1"),
        TransactionRecord("tx2", "a", "b", 800_000, T1, "REF-2", case_id="c1"),
        TransactionRecord("tx3", "b", "a", 500_000, T2, "REF-3", case_id="c1"),
    ]
    res = trace_case_funds(
        primary_claim=DisputedClaim("c1", "v", 1_000_000, "tx1"),
        accounts=accounts,
        transactions=txs,
    )
    assert res["cycle_detected"] is True
    assert _node(res, "a")["attributed_retained_paise"] == 700_000
    assert _node(res, "b")["attributed_retained_paise"] == 300_000
    assert res["total_accounted_paise"] == 1_000_000


def test_overlapping_victim_claims_never_double_count():
    accounts = [
        AccountSnapshot("v1", "Victim 1", "V1", "victim", 500_000, False),
        AccountSnapshot("v2", "Victim 2", "V2", "victim", 500_000, False),
        AccountSnapshot("hub", "Hub", "Hub", "intermediary", 0, True),
        AccountSnapshot("r", "Recipient", "R", "recipient", 0, True),
    ]
    txs = [
        TransactionRecord("t1", "v1", "hub", 500_000, T0, "REF-1", case_id="c1"),
        TransactionRecord("t2", "v2", "hub", 500_000, T1, "REF-2", case_id="c2"),
        TransactionRecord("t3", "hub", "r", 700_000, T2, "REF-3"),
    ]
    c1 = DisputedClaim("c1", "v1", 500_000, "t1")
    c2 = DisputedClaim("c2", "v2", 500_000, "t2")
    res_c1 = trace_case_funds(primary_claim=c1, overlapping_claims=[c2], accounts=accounts, transactions=txs)
    res_c2 = trace_case_funds(primary_claim=c2, overlapping_claims=[c1], accounts=accounts, transactions=txs)
    assert res_c1["total_accounted_paise"] == 500_000
    assert res_c2["total_accounted_paise"] == 500_000
    # Under FIFO: v1 (500k) exits first to r; v2 sends 200k to r and keeps 300k in hub.
    assert _node(res_c1, "r")["attributed_retained_paise"] == 500_000
    assert _node(res_c2, "r")["attributed_retained_paise"] == 200_000
    assert _node(res_c2, "hub")["attributed_retained_paise"] == 300_000
    assert _node(res_c1, "r")["other_claims_retained_paise"] == 200_000
    assert len(res_c1["contention_events"]) == 1


def test_fifo_vs_pro_rata_mixed_funds():
    accounts = [
        AccountSnapshot("v", "Victim", "V", "victim", 1_000_000, False),
        AccountSnapshot("m", "Mixed", "M", "intermediary", 1_000_000, True),  # ₹10k prior unrelated funds
        AccountSnapshot("r", "Recipient", "R", "recipient", 0, True),
    ]
    txs = [
        TransactionRecord("t1", "v", "m", 1_000_000, T0, "REF-1", case_id="c1"),
        TransactionRecord("t2", "m", "r", 1_000_000, T1, "REF-2", case_id="c1"),
    ]
    fifo = trace_case_funds(
        primary_claim=DisputedClaim("c1", "v", 1_000_000, "t1"),
        accounts=accounts,
        transactions=txs,
        policy_name="fifo",
    )
    pro_rata = trace_case_funds(
        primary_claim=DisputedClaim("c1", "v", 1_000_000, "t1"),
        accounts=accounts,
        transactions=txs,
        policy_name="pro_rata",
    )
    # FIFO: prior unrelated ₹10k leaves first, so disputed ₹10k remains in M.
    assert _node(fifo, "m")["attributed_retained_paise"] == 1_000_000
    assert _node(fifo, "r")["attributed_retained_paise"] == 0
    # Pro-rata: 50/50 split -> ₹5k remains in M, ₹5k moves to R.
    assert _node(pro_rata, "m")["attributed_retained_paise"] == 500_000
    assert _node(pro_rata, "r")["attributed_retained_paise"] == 500_000
    assert fifo["total_accounted_paise"] == 1_000_000
    assert pro_rata["total_accounted_paise"] == 1_000_000
