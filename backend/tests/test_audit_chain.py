"""Unit tests for SHA-256 hash-chained tamper-evident audit log."""

from app.services.audit_chain import (
    GENESIS_HASH,
    AuditRecordView,
    build_disposable_tamper_demo,
    canonical_serialize,
    compute_entry_hash,
    verify_chain,
)


def _make_chain() -> list[AuditRecordView]:
    entries: list[AuditRecordView] = []
    prev = GENESIS_HASH
    specs = [
        (1, "case_opened", {"disputed_amount_paise": 1_000_000, "z": 1, "a": 2}),
        (2, "money_traced", {"retained_paise": 300_000, "withdrawn_paise": 700_000}),
        (3, "hold_proposed", {"proposed_amount_paise": 200_000}),
    ]
    for seq, action, payload in specs:
        canon = canonical_serialize(payload)
        ts = f"2026-12-31T09:0{seq}:00+00:00"
        curr = compute_entry_hash(
            previous_hash=prev,
            case_id="case_test",
            sequence_number=seq,
            action=action,
            actor_label="system",
            created_at_iso=ts,
            canonical_payload=canon,
        )
        entries.append(
            AuditRecordView(
                id=f"e{seq}",
                case_id="case_test",
                sequence_number=seq,
                action=action,
                actor_label="system",
                canonical_payload=canon,
                previous_hash=prev,
                current_hash=curr,
                created_at_iso=ts,
            )
        )
        prev = curr
    return entries


def test_canonical_serialization_deterministic():
    assert canonical_serialize({"b": 1, "a": 2}) == canonical_serialize({"a": 2, "b": 1})


def test_valid_chain_and_empty_chain_pass():
    empty = verify_chain([])
    assert empty.is_valid is True
    assert empty.checked_count == 0

    chain = _make_chain()
    res = verify_chain(chain)
    assert res.is_valid is True
    assert res.checked_count == 3


def test_changed_payload_detected():
    chain = _make_chain()
    chain[1] = AuditRecordView(
        **{
            **chain[1].__dict__,
            "canonical_payload": canonical_serialize({"retained_paise": 999_999, "withdrawn_paise": 700_000}),
        }
    )
    res = verify_chain(chain)
    assert res.is_valid is False
    assert res.first_invalid_sequence == 2
    assert res.failure_reason == "hash_mismatch"


def test_changed_previous_hash_detected():
    chain = _make_chain()
    chain[2] = AuditRecordView(**{**chain[2].__dict__, "previous_hash": "f" * 64})
    res = verify_chain(chain)
    assert res.is_valid is False
    assert res.first_invalid_sequence == 3
    assert res.failure_reason == "previous_hash_mismatch"


def test_missing_middle_record_detected():
    chain = _make_chain()
    del chain[1]
    res = verify_chain(chain)
    assert res.is_valid is False
    assert res.first_invalid_sequence == 3
    assert res.failure_reason == "sequence_gap"


def test_disposable_tamper_demo_keeps_original_intact():
    chain = _make_chain()
    demo = build_disposable_tamper_demo(chain)
    assert demo["database_unchanged"] is True
    assert demo["original_chain_valid"] is True
    assert demo["tampered_chain_valid"] is False
    assert verify_chain(chain).is_valid is True
