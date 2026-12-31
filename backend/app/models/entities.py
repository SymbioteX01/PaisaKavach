"""SQLAlchemy 2.x entity models aligned with supabase/migrations/0001_initial_schema.sql."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Account(Base):
    __tablename__ = "accounts"
    __table_args__ = (
        CheckConstraint("opening_balance_paise >= 0", name="ck_accounts_opening_non_neg"),
        CheckConstraint(
            "account_type IN ('victim','intermediary','recipient','cash_withdrawal','external_exit','unknown')",
            name="ck_accounts_type",
        ),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    holder_name: Mapped[str] = mapped_column(String(160), nullable=False)
    account_label: Mapped[str] = mapped_column(String(160), nullable=False)
    account_type: Mapped[str] = mapped_column(String(40), nullable=False)
    opening_balance_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    is_hold_eligible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    demo_status: Mapped[str] = mapped_column(String(40), nullable=False, default="synthetic_demo")


class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint("disputed_amount_paise > 0", name="ck_cases_amount_pos"),
        CheckConstraint(
            "status IN ('open','traced','pending_review','approved_demo','closed_demo')",
            name="ck_cases_status",
        ),
        CheckConstraint("attribution_policy IN ('fifo','pro_rata')", name="ck_cases_policy"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    victim_account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), nullable=False)
    disputed_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="open")
    attribution_policy: Mapped[str] = mapped_column(String(24), nullable=False, default="fifo")
    related_check_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    demo_status: Mapped[str] = mapped_column(String(40), nullable=False, default="synthetic_demo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="ck_transactions_amount_pos"),
        CheckConstraint(
            "destination_type IN ('account','cash_withdrawal','external_exit','unknown')",
            name="ck_transactions_dest_type",
        ),
        Index("idx_transactions_order", "occurred_at", "transaction_reference", "id"),
        Index("idx_transactions_from", "from_account_id"),
        Index("idx_transactions_to", "to_account_id"),
        Index("idx_transactions_case", "case_id"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    case_id: Mapped[str | None] = mapped_column(ForeignKey("cases.id", ondelete="SET NULL"), nullable=True)
    from_account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), nullable=False)
    to_account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id"), nullable=True)
    destination_type: Mapped[str] = mapped_column(String(40), nullable=False, default="account")
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    transaction_reference: Mapped[str] = mapped_column(String(120), nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    demo_status: Mapped[str] = mapped_column(String(40), nullable=False, default="synthetic_demo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CheckRecord(Base):
    __tablename__ = "checks"
    __table_args__ = (
        CheckConstraint("score >= 0 AND score <= 100", name="ck_checks_score_range"),
        CheckConstraint("input_kind IN ('message','upi_id')", name="ck_checks_kind"),
        CheckConstraint("verdict IN ('green','amber','red')", name="ck_checks_verdict"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    input_kind: Mapped[str] = mapped_column(String(24), nullable=False)
    input_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    input_preview: Mapped[str] = mapped_column(String(260), nullable=False, default="")
    input_length: Mapped[int] = mapped_column(Integer, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    verdict: Mapped[str] = mapped_column(String(16), nullable=False)
    verdict_label: Mapped[str] = mapped_column(String(120), nullable=False)
    reasons_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    next_action: Mapped[str] = mapped_column(Text, nullable=False)
    demo_status: Mapped[str] = mapped_column(String(40), nullable=False, default="synthetic_demo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class Hold(Base):
    __tablename__ = "holds"
    __table_args__ = (
        CheckConstraint("proposed_amount_paise >= 0", name="ck_holds_proposed_non_neg"),
        CheckConstraint("account_total_balance_paise >= 0", name="ck_holds_total_non_neg"),
        CheckConstraint("unattributed_balance_paise >= 0", name="ck_holds_unattr_non_neg"),
        CheckConstraint(
            "status IN ('proposed','approved_demo','pending_review','rejected','superseded')",
            name="ck_holds_status",
        ),
        UniqueConstraint("case_id", "account_id", name="uq_holds_case_account"),
        Index("idx_holds_case_id", "case_id"),
    )

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), nullable=False)
    proposed_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    account_total_balance_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    unattributed_balance_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reasons_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    supporting_tx_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    known_facts_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    uncertainties_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed")
    reviewed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    decision_idempotency_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"
    __table_args__ = (
        CheckConstraint("sequence_number >= 1", name="ck_ledger_seq_pos"),
        UniqueConstraint("case_id", "sequence_number", name="uq_ledger_case_seq"),
        Index("idx_ledger_case_seq", "case_id", "sequence_number"),
    )

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    actor_label: Mapped[str] = mapped_column(String(120), nullable=False, default="system_demo")
    canonical_payload: Mapped[str] = mapped_column(Text, nullable=False)
    previous_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    current_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
