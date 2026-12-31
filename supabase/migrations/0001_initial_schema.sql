-- PaisaKavach initial PostgreSQL / Supabase migration
-- All monetary amounts are stored as exact integer paise (1 INR = 100 paise).
-- All sample records are clearly marked synthetic demo data.

CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,
    holder_name TEXT NOT NULL,
    account_label TEXT NOT NULL,
    account_type TEXT NOT NULL CHECK (
        account_type IN ('victim', 'intermediary', 'recipient', 'cash_withdrawal', 'external_exit', 'unknown')
    ),
    opening_balance_paise BIGINT NOT NULL CHECK (opening_balance_paise >= 0),
    is_hold_eligible BOOLEAN NOT NULL DEFAULT TRUE,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    demo_status TEXT NOT NULL DEFAULT 'synthetic_demo'
);

CREATE TABLE IF NOT EXISTS cases (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    victim_account_id TEXT NOT NULL REFERENCES accounts(id),
    disputed_amount_paise BIGINT NOT NULL CHECK (disputed_amount_paise > 0),
    status TEXT NOT NULL CHECK (
        status IN ('open', 'traced', 'pending_review', 'approved_demo', 'closed_demo')
    ),
    attribution_policy TEXT NOT NULL DEFAULT 'fifo' CHECK (
        attribution_policy IN ('fifo', 'pro_rata')
    ),
    related_check_id TEXT,
    demo_status TEXT NOT NULL DEFAULT 'synthetic_demo',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    case_id TEXT REFERENCES cases(id) ON DELETE SET NULL,
    from_account_id TEXT NOT NULL REFERENCES accounts(id),
    to_account_id TEXT REFERENCES accounts(id),
    destination_type TEXT NOT NULL DEFAULT 'account' CHECK (
        destination_type IN ('account', 'cash_withdrawal', 'external_exit', 'unknown')
    ),
    amount_paise BIGINT NOT NULL CHECK (amount_paise > 0),
    occurred_at TIMESTAMPTZ NOT NULL,
    transaction_reference TEXT NOT NULL,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    demo_status TEXT NOT NULL DEFAULT 'synthetic_demo',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_transactions_occurred_at ON transactions (occurred_at, transaction_reference, id);
CREATE INDEX IF NOT EXISTS idx_transactions_from_account ON transactions (from_account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_to_account ON transactions (to_account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_case_id ON transactions (case_id);

CREATE TABLE IF NOT EXISTS checks (
    id TEXT PRIMARY KEY,
    input_kind TEXT NOT NULL CHECK (input_kind IN ('message', 'upi_id')),
    input_sha256 TEXT NOT NULL,
    input_preview TEXT NOT NULL DEFAULT '',
    input_length INTEGER NOT NULL CHECK (input_length >= 0),
    score INTEGER NOT NULL CHECK (score >= 0 AND score <= 100),
    verdict TEXT NOT NULL CHECK (verdict IN ('green', 'amber', 'red')),
    verdict_label TEXT NOT NULL,
    reasons_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    next_action TEXT NOT NULL,
    demo_status TEXT NOT NULL DEFAULT 'synthetic_demo',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS holds (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    account_id TEXT NOT NULL REFERENCES accounts(id),
    proposed_amount_paise BIGINT NOT NULL CHECK (proposed_amount_paise >= 0),
    account_total_balance_paise BIGINT NOT NULL CHECK (account_total_balance_paise >= 0),
    unattributed_balance_paise BIGINT NOT NULL CHECK (unattributed_balance_paise >= 0),
    reasons_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    supporting_tx_ids_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    known_facts_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    uncertainties_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    status TEXT NOT NULL CHECK (
        status IN ('proposed', 'approved_demo', 'pending_review', 'rejected', 'superseded')
    ),
    reviewed_by TEXT,
    decision_note TEXT,
    decision_idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_holds_case_account UNIQUE (case_id, account_id)
);

CREATE INDEX IF NOT EXISTS idx_holds_case_id ON holds (case_id);

CREATE TABLE IF NOT EXISTS ledger_entries (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    sequence_number INTEGER NOT NULL CHECK (sequence_number >= 1),
    action TEXT NOT NULL,
    actor_label TEXT NOT NULL DEFAULT 'system_demo',
    canonical_payload TEXT NOT NULL,
    previous_hash TEXT NOT NULL,
    current_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_ledger_case_seq UNIQUE (case_id, sequence_number)
);

CREATE INDEX IF NOT EXISTS idx_ledger_case_seq ON ledger_entries (case_id, sequence_number);
