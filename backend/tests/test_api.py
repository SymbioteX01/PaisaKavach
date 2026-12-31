"""Integration tests for FastAPI endpoints, idempotency, conflict checks, and demo reset."""

from __future__ import annotations


def test_health_endpoint(test_client):
    client, _ = test_client
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["demo_mode"] is True
    assert body["real_bank_connection"] is False


def test_check_lifecycle_and_validation(test_client):
    client, _ = test_client
    bad = client.post("/check", json={"text": "   ", "input_kind": "message"})
    assert bad.status_code == 422

    res = client.post(
        "/check",
        json={"text": "Pay ₹10,000 now or your electricity is cut tonight!", "input_kind": "message"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["score"] == 92
    assert data["verdict"] == "red"
    assert data["id"] is not None

    deleted = client.delete(f"/checks/{data['id']}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_cases_trail_and_missing_case(test_client):
    client, _ = test_client
    missing = client.get("/cases/does_not_exist")
    assert missing.status_code == 404

    trail_res = client.get("/cases/case_asha_001/trail")
    assert trail_res.status_code == 200
    trail = trail_res.json()
    assert trail["disputed_amount_paise"] == 1_000_000
    assert trail["retained_in_accounts_paise"] == 300_000
    assert trail["withdrawn_cash_paise"] == 700_000
    assert trail["total_accounted_paise"] == 1_000_000


def test_hold_decision_idempotency_conflict_and_audit(test_client):
    client, _ = test_client
    missing_hold = client.post("/holds/missing_id/decision", json={"action": "approve_demo"})
    assert missing_hold.status_code == 404

    holds_res = client.get("/cases/case_asha_001/holds")
    assert holds_res.status_code == 200
    ravi_hold = next(h for h in holds_res.json()["holds"] if h["account_id"] == "acc_ravi")
    assert ravi_hold["proposed_amount_paise"] == 200_000
    assert ravi_hold["unattributed_balance_paise"] == 4_800_000

    # Approve with idempotency key
    approve = client.post(
        f"/holds/{ravi_hold['id']}/decision",
        json={"action": "approve_demo", "reviewer_label": "Judge Demo", "idempotency_key": "idem-key-001"},
    )
    assert approve.status_code == 200
    assert approve.json()["hold"]["status"] == "approved_demo"
    assert approve.json()["real_bank_action"] is False

    # Same idempotency key -> safe replay
    replay = client.post(
        f"/holds/{ravi_hold['id']}/decision",
        json={"action": "approve_demo", "reviewer_label": "Judge Demo", "idempotency_key": "idem-key-001"},
    )
    assert replay.status_code == 200
    assert replay.json()["idempotent_replay"] is True

    # Conflicting decision -> 409 Conflict
    conflict = client.post(
        f"/holds/{ravi_hold['id']}/decision",
        json={"action": "reject", "reviewer_label": "Judge Demo", "idempotency_key": "idem-key-002"},
    )
    assert conflict.status_code == 409

    # Audit chain verifies cleanly including new decision entry
    verify = client.get("/cases/case_asha_001/verify")
    assert verify.status_code == 200
    assert verify.json()["is_valid"] is True
    assert verify.json()["checked_count"] == 5

    # Tamper demo detects modified disposable copy without harming DB
    tamper = client.post("/cases/case_asha_001/verify/tamper-demo")
    assert tamper.status_code == 200
    assert tamper.json()["database_unchanged"] is True
    assert tamper.json()["tampered_chain_valid"] is False

    verify_after = client.get("/cases/case_asha_001/verify")
    assert verify_after.json()["is_valid"] is True

    # Reset restores exact starting state
    reset = client.post("/demo/reset")
    assert reset.status_code == 200
    holds_reset = client.get("/cases/case_asha_001/holds").json()["holds"]
    ravi_reset = next(h for h in holds_reset if h["account_id"] == "acc_ravi")
    assert ravi_reset["status"] == "proposed"


def test_account_risk_and_complaint_draft_endpoints(test_client):
    client, _ = test_client
    risk = client.get("/cases/case_asha_001/account-risk")
    assert risk.status_code == 200
    assert len(risk.json()["accounts"]) >= 1

    draft = client.get("/cases/case_asha_001/complaint-draft")
    assert draft.status_code == 200
    assert "DRAFT INCIDENT SUMMARY" in draft.json()["text"]
    assert "NOT FILED" in draft.json()["text"]
