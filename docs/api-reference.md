# API Reference

Base URL (local default): `http://127.0.0.1:8000`
Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`

> All endpoints operate on **synthetic demo data** only. No endpoint connects to a real bank, NPCI rail, or police portal.

## Health
- `GET /health` — Returns API status, DB mode (`sqlite_fallback` or `postgresql`), `demo_mode: true`, `real_bank_connection: false`, and `tamper_demo_enabled`.

## Scam-Warning Check
- `GET /check/rules` — Exposes deterministic rule IDs, weights, caps, and descriptions.
- `POST /check` — Body: `{ "text": "...", "input_kind": "message" | "upi_id", "persist": true }`.
  - Messages are scanned offline without executing URLs or calling an LLM.
  - UPI IDs undergo **format checks only** (no identity verification).
- `GET /checks` — Returns up to 25 recent minimized check previews and hashes.
- `DELETE /checks/{check_id}` — Deletes a stored minimized check record.

## Cases & Exact-Paise Tracing
- `GET /cases` — Lists synthetic demo cases and `default_case_id` (`case_asha_001`).
- `POST /cases` — Creates a custom synthetic demo case with exact integer `disputed_amount_paise`.
- `GET /cases/{case_id}` — Returns case summary metadata.
- `GET /cases/{case_id}/trail?policy=fifo|pro_rata` — Runs deterministic graph trace and returns `nodes`, `edges`, `retained_in_accounts_paise`, `withdrawn_cash_paise`, `unresolved_paise`, `total_accounted_paise`, `cycles`, and `warnings`.
- `GET /cases/{case_id}/account-risk` — Returns optional synthetic `scikit-learn` logistic regression flow-pattern disclosure (separate from message checking; gracefully degrades if unavailable).
- `GET /cases/{case_id}/complaint-draft` — Returns copyable/downloadable draft incident summary marked `DRAFT ONLY` / `NOT FILED`.

## Proportionate Holds
- `GET /cases/{case_id}/holds` — Lists hold proposals sorted deterministically with `known_facts`, `uncertainties`, and `supporting_tx_ids`.
- `POST /holds/{hold_id}/decision` — Body: `{ "action": "approve_demo" | "send_to_review" | "reject", "reviewer_label": "...", "note": "...", "idempotency_key": "..." }`.
  - Safe identical retries return `200 OK` with `idempotent_replay: true`.
  - Conflicting duplicate decisions return `409 Conflict`.
  - Always appends an entry to the SHA-256 audit log and sets `real_bank_action: false`.

## Tamper-Evident Audit Log
- `GET /cases/{case_id}/ledger` — Lists chronological entries with `sequence_number`, `canonical_payload`, `previous_hash`, and `current_hash`.
- `GET /cases/{case_id}/verify` — Recomputes the full SHA-256 chain and flags the first invalid record or sequence gap.
- `POST /cases/{case_id}/verify/tamper-demo` — Clones entries in memory, alters a disposable copy, and proves verification catches it without mutating the database. (Gated by `ENABLE_TAMPER_DEMO=true`.)

## Demo Control
- `POST /demo/reset` — Restores Asha’s `₹10,000` case, Meera’s secondary case, holds, and audit log to their exact starting state.

## Consistent Error Format
```json
{
  "error": "http_error",
  "detail": "Case 'does_not_exist' was not found.",
  "status_code": 404
}
```
