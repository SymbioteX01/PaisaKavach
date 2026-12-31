"""Tamper-evident SHA-256 hash-chained audit log utilities.

IMPORTANT:
- This is a hash-chained audit log, NOT a blockchain.
- It detects modifications to recorded entries relative to the chain, but does NOT
  prove the underlying real-world bank transactions are authentic, nor does it
  prevent a privileged administrator with full database write access from
  rewriting the entire chain from scratch.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from typing import Any

GENESIS_HASH = "0" * 64
HASH_ALGORITHM = "sha256"
SERIALIZATION_SPEC = "canonical_json_v1:sort_keys=true,separators=(',',':'),ensure_ascii=true"


def canonical_serialize(payload: dict[str, Any]) -> str:
    """Return a deterministic canonical JSON string for audit hashing."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def compute_entry_hash(
    *,
    previous_hash: str,
    case_id: str,
    sequence_number: int,
    action: str,
    actor_label: str,
    created_at_iso: str,
    canonical_payload: str,
) -> str:
    """Compute SHA-256 over the previous hash, envelope metadata, and canonical payload."""
    preimage = "|".join(
        [
            "paisakavach-audit-v1",
            previous_hash,
            case_id,
            str(sequence_number),
            action,
            actor_label,
            created_at_iso,
            canonical_payload,
        ]
    )
    return hashlib.sha256(preimage.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AuditRecordView:
    id: str
    case_id: str
    sequence_number: int
    action: str
    actor_label: str
    canonical_payload: str
    previous_hash: str
    current_hash: str
    created_at_iso: str


@dataclass(frozen=True)
class AuditVerificationResult:
    is_valid: bool
    checked_count: int
    algorithm: str
    serialization_spec: str
    headline: str
    explanation: str
    limitations_note: str
    first_invalid_entry_id: str | None
    first_invalid_sequence: int | None
    failure_reason: str | None
    entry_statuses: dict[str, str]


_LIMITATIONS_NOTE = (
    "Hash chaining detects edits to recorded entries and broken links between them. "
    "It does not prove that underlying real-world transactions are authentic, and a "
    "privileged database administrator could still rewrite an entire chain unless "
    "entries are externally anchored."
)


def verify_chain(entries: list[AuditRecordView]) -> AuditVerificationResult:
    """Verify an ordered sequence of audit-log entries for a single case."""
    if not entries:
        return AuditVerificationResult(
            is_valid=True,
            checked_count=0,
            algorithm=HASH_ALGORITHM,
            serialization_spec=SERIALIZATION_SPEC,
            headline="No audit entries recorded yet.",
            explanation="The chain is empty, so there are zero records to verify.",
            limitations_note=_LIMITATIONS_NOTE,
            first_invalid_entry_id=None,
            first_invalid_sequence=None,
            failure_reason=None,
            entry_statuses={},
        )

    ordered = sorted(entries, key=lambda item: item.sequence_number)
    expected_previous = GENESIS_HASH
    expected_sequence = 1
    statuses: dict[str, str] = {}

    for entry in ordered:
        # 1. Verify contiguous sequence numbers (detects deleted/missing middle entry).
        if entry.sequence_number != expected_sequence:
            statuses[entry.id] = "broken_link"
            return AuditVerificationResult(
                is_valid=False,
                checked_count=len(statuses),
                algorithm=HASH_ALGORITHM,
                serialization_spec=SERIALIZATION_SPEC,
                headline=(
                    "Record integrity could not be verified. "
                    "An entry may have changed or the chain may be incomplete."
                ),
                explanation=(
                    f"Expected sequence #{expected_sequence}, but found #{entry.sequence_number} "
                    f"(entry {entry.id}). One or more records may be missing or out of order."
                ),
                limitations_note=_LIMITATIONS_NOTE,
                first_invalid_entry_id=entry.id,
                first_invalid_sequence=entry.sequence_number,
                failure_reason="sequence_gap",
                entry_statuses=statuses,
            )

        # 2. Verify link to preceding record's hash.
        if entry.previous_hash != expected_previous:
            statuses[entry.id] = "broken_link"
            return AuditVerificationResult(
                is_valid=False,
                checked_count=len(statuses),
                algorithm=HASH_ALGORITHM,
                serialization_spec=SERIALIZATION_SPEC,
                headline=(
                    "Record integrity could not be verified. "
                    "An entry may have changed or the chain may be incomplete."
                ),
                explanation=(
                    f"Entry #{entry.sequence_number} ({entry.id}) references a different previous hash "
                    "than the preceding verified entry."
                ),
                limitations_note=_LIMITATIONS_NOTE,
                first_invalid_entry_id=entry.id,
                first_invalid_sequence=entry.sequence_number,
                failure_reason="previous_hash_mismatch",
                entry_statuses=statuses,
            )

        # 3. Verify canonical JSON form.
        try:
            parsed = json.loads(entry.canonical_payload)
            if not isinstance(parsed, dict) or canonical_serialize(parsed) != entry.canonical_payload:
                raise ValueError("Payload is not in canonical JSON format.")
        except (ValueError, TypeError):
            statuses[entry.id] = "tampered"
            return AuditVerificationResult(
                is_valid=False,
                checked_count=len(statuses),
                algorithm=HASH_ALGORITHM,
                serialization_spec=SERIALIZATION_SPEC,
                headline=(
                    "Record integrity could not be verified. "
                    "An entry may have changed or the chain may be incomplete."
                ),
                explanation=(
                    f"Entry #{entry.sequence_number} ({entry.id}) payload failed canonical serialization check."
                ),
                limitations_note=_LIMITATIONS_NOTE,
                first_invalid_entry_id=entry.id,
                first_invalid_sequence=entry.sequence_number,
                failure_reason="non_canonical_payload",
                entry_statuses=statuses,
            )

        # 4. Recompute SHA-256 fingerprint.
        recomputed = compute_entry_hash(
            previous_hash=entry.previous_hash,
            case_id=entry.case_id,
            sequence_number=entry.sequence_number,
            action=entry.action,
            actor_label=entry.actor_label,
            created_at_iso=entry.created_at_iso,
            canonical_payload=entry.canonical_payload,
        )
        if recomputed != entry.current_hash:
            statuses[entry.id] = "tampered"
            return AuditVerificationResult(
                is_valid=False,
                checked_count=len(statuses),
                algorithm=HASH_ALGORITHM,
                serialization_spec=SERIALIZATION_SPEC,
                headline=(
                    "Record integrity could not be verified. "
                    "An entry may have changed or the chain may be incomplete."
                ),
                explanation=(
                    f"Entry #{entry.sequence_number} ({entry.id}, action '{entry.action}') "
                    "fingerprint does not match its stored SHA-256 hash. Content was altered."
                ),
                limitations_note=_LIMITATIONS_NOTE,
                first_invalid_entry_id=entry.id,
                first_invalid_sequence=entry.sequence_number,
                failure_reason="hash_mismatch",
                entry_statuses=statuses,
            )

        statuses[entry.id] = "verified"
        expected_previous = entry.current_hash
        expected_sequence += 1

    return AuditVerificationResult(
        is_valid=True,
        checked_count=len(ordered),
        algorithm=HASH_ALGORITHM,
        serialization_spec=SERIALIZATION_SPEC,
        headline="Record integrity verified for the checked entries.",
        explanation=(
            f"All {len(ordered)} entries match their canonical SHA-256 fingerprints "
            "and link cleanly back to the genesis hash."
        ),
        limitations_note=_LIMITATIONS_NOTE,
        first_invalid_entry_id=None,
        first_invalid_sequence=None,
        failure_reason=None,
        entry_statuses=statuses,
    )


def build_disposable_tamper_demo(
    entries: list[AuditRecordView], target_sequence: int | None = None
) -> dict[str, Any]:
    """Modify a disposable in-memory copy of one entry and prove verification catches it.

    Never modifies persisted database rows.
    """
    if not entries:
        raise ValueError("Cannot demonstrate tamper detection on an empty ledger.")

    ordered = sorted(entries, key=lambda item: item.sequence_number)
    chosen_idx = 0
    if target_sequence is not None:
        for idx, item in enumerate(ordered):
            if item.sequence_number == target_sequence:
                chosen_idx = idx
                break
    elif len(ordered) >= 2:
        chosen_idx = 1

    original = ordered[chosen_idx]
    payload = copy.deepcopy(json.loads(original.canonical_payload))
    tampered_field = "tamper_demo_note"
    original_value: Any = None
    tampered_value: Any = "altered_amount_or_note_in_disposable_copy"

    # Prefer altering a realistic numeric paise field when present.
    for key in ("disputed_amount_paise", "proposed_amount_paise", "amount_paise", "held_amount_paise"):
        if key in payload and isinstance(payload[key], int):
            tampered_field = key
            original_value = payload[key]
            tampered_value = payload[key] + 100000  # +₹1,000 in disposable copy
            payload[key] = tampered_value
            break
    else:
        payload[tampered_field] = tampered_value

    disposable_copy = list(ordered)
    disposable_copy[chosen_idx] = AuditRecordView(
        id=original.id,
        case_id=original.case_id,
        sequence_number=original.sequence_number,
        action=original.action,
        actor_label=original.actor_label,
        canonical_payload=canonical_serialize(payload),
        previous_hash=original.previous_hash,
        current_hash=original.current_hash,  # Kept unchanged to simulate silent edit
        created_at_iso=original.created_at_iso,
    )

    real_result = verify_chain(ordered)
    tampered_result = verify_chain(disposable_copy)

    return {
        "database_unchanged": True,
        "original_chain_valid": real_result.is_valid,
        "tampered_entry_id": original.id,
        "tampered_sequence": original.sequence_number,
        "tampered_action": original.action,
        "tampered_field": tampered_field,
        "original_value": original_value,
        "tampered_value": tampered_value,
        "tampered_chain_valid": tampered_result.is_valid,
        "failure_reason": tampered_result.failure_reason,
        "headline": tampered_result.headline,
        "explanation": tampered_result.explanation,
        "limitations_note": tampered_result.limitations_note,
    }
