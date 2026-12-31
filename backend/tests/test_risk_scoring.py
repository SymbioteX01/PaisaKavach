"""Unit tests for deterministic scam-warning risk checker."""

import pytest

from app.services.risk_scoring import MAX_INPUT_LENGTH, analyze_input


def test_electricity_pdf_example_scores_92_red():
    res = analyze_input("Pay ₹10,000 now or your electricity is cut tonight!", "message")
    assert res["verdict"] == "red"
    assert res["score"] == 92
    assert len(res["reasons"]) == 3


def test_bank_blocked_verification_fee_example_red():
    res = analyze_input(
        "Your bank account will be blocked today. Pay a ₹2 verification fee using this link immediately.",
        "message",
    )
    assert res["verdict"] == "red"
    assert res["score"] >= 80
    assert len(res["reasons"]) == 3
    assert "not a statistically calibrated probability" in res["score_note"].lower()


def test_benign_statement_example_green_without_guarantee():
    res = analyze_input(
        "Your monthly statement is available. Open your bank's official app to review it.",
        "message",
    )
    assert res["verdict"] == "green"
    assert res["score"] == 0
    assert "not a guarantee" in res["safety_guarantee_note"].lower()


def test_empty_and_too_long_input_rejected():
    with pytest.raises(ValueError):
        analyze_input("   ", "message")
    with pytest.raises(ValueError):
        analyze_input("a" * (MAX_INPUT_LENGTH + 1), "message")


def test_duplicate_signals_do_not_inflate_score():
    single = analyze_input("Act immediately!", "message")
    repeated = analyze_input("immediately immediately immediately urgent tonight asap now", "message")
    assert repeated["score"] == single["score"]


def test_unicode_and_malicious_payload_treated_as_plain_data():
    payload = "<script>alert('xss')</script> नमस्ते 🚨 Pay ₹500 now via http://127.0.0.1/steal"
    res = analyze_input(payload, "message")
    assert res["verdict"] in ("amber", "red")
    assert "127.0.0.1" not in res["input_preview"]
    assert "[link-removed]" in res["input_preview"]


def test_upi_format_check_separated_from_identity():
    res_ok = analyze_input("ravi.shop@okhdfcbank", "upi_id")
    assert res_ok["input_kind"] == "upi_id"
    assert res_ok["verdict"] == "green"
    assert "cannot verify" in res_ok["score_note"].lower()

    res_risky = analyze_input("kyc-refund-helpdesk@unknownbank", "upi_id")
    assert res_risky["verdict"] in ("amber", "red")
