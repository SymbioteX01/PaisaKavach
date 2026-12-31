# PaisaKavach Architecture

## Overview

PaisaKavach connects four transparent stages into a single case workflow:

**CHECK → CHASE → CLEAR → VERIFY**

```mermaid
flowchart LR
  User["User / Judge Browser"]
  FE["React + TypeScript + Vite\n(Sticker-book UI, @xyflow/react, Motion)"]
  API["FastAPI Backend\n(Pydantic v2 validation, narrow CORS)"]
  DB["SQLite (local fallback)\nor Supabase PostgreSQL"]

  CheckSvc["risk_scoring.py\nDeterministic rules + UPI format"]
  TraceSvc["tracing.py\nNetworkX + exact-paise FIFO/Pro-rata"]
  HoldSvc["hold_recommendations.py\nBounded proportionate proposals"]
  AuditSvc["audit_chain.py\nCanonical JSON + SHA-256 chain"]
  MLSvc["account_risk_model.py\nOptional synthetic sklearn demo"]

  User --> FE --> API
  API --> CheckSvc
  API --> TraceSvc
  API --> HoldSvc
  API --> AuditSvc
  API --> MLSvc
  API --> DB
```

## Core Design Choices

### 1. Exact Integer-Paise Accounting
- Every amount is stored as `BIGINT` paise (`1 INR = 100 paise`).
- `money.py` rejects `float` and `bool` inputs for rupee conversion.
- Proportional splits (used in the optional Pro-Rata policy) use exact integer largest-remainder arithmetic.
- Invariant enforced in `tracing.py`:
  `retained_in_accounts_paise + withdrawn_cash_paise + unresolved_paise == disputed_amount_paise`

### 2. Configurable Attribution Policy
- Default: `FIFOAttributionPolicy` (earliest incoming funds leave first).
- Optional comparison: `ProRataAttributionPolicy`.
- Equal timestamps break ties deterministically by `(occurred_at_utc, transaction_reference, tx_id)`.
- NetworkX `DiGraph` detects cycles (`simple_cycles`), while lot-queue tracking prevents double-counting and infinite loops.
- Overlapping victim claims share the same lot queue, so no rupee can be claimed twice by two victims.

### 3. Separation of Concerns
- Message-risk scoring (`risk_scoring.py`) inspects untrusted text offline without any LLM API key.
- Account-level behavioral scoring (`account_risk_model.py`) is an optional, synthetic-data `LogisticRegression` demo kept completely separate from message checking and never used to block accounts.
- Human review decisions (`POST /holds/{hold_id}/decision`) require explicit action, support idempotency keys, reject conflicting duplicates with `409 Conflict`, and append to the hash-chained audit log.

### 4. Tamper-Evident Audit Log (Not a Blockchain)
- Canonical serialization: `json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=True)`.
- Hash preimage:
  `paisakavach-audit-v1|<previous_hash>|<case_id>|<sequence_number>|<action>|<actor_label>|<created_at_utc>|<canonical_payload>`
- Genesis previous hash: 64 zeros (`"0" * 64`).
- Verifier detects sequence gaps, broken links, non-canonical payloads, and content mismatches.
- The disposable tamper demo clones entries in memory so the persisted dataset is never corrupted.

### 5. Database Compatibility
- ORM models use SQLAlchemy 2.x targeting PostgreSQL (via `DATABASE_URL` and `supabase/migrations/0001_initial_schema.sql`) with an automatic SQLite fallback for zero-setup local demos.
- `to_utc_iso` normalizes timestamps to UTC without sub-second drift across SQLite and PostgreSQL so hash verification behaves identically on both engines.
