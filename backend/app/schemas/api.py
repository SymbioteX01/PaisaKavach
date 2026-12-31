"""Pydantic v2 request and response schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class CheckRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000, description="Untrusted message text or UPI ID to inspect.")
    input_kind: Literal["message", "upi_id"] = Field(default="message")
    persist: bool = Field(default=True, description="Whether to store a minimized check record in demo DB.")

    @field_validator("text")
    @classmethod
    def _strip_check(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Please enter a message or UPI ID before checking.")
        return stripped


class CreateCaseRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=120)
    summary: str = Field(default="", max_length=500)
    victim_name: str = Field(default="Demo Reporter", min_length=2, max_length=80)
    disputed_amount_paise: int = Field(..., gt=0, le=100_000_000_00)
    attribution_policy: Literal["fifo", "pro_rata"] = Field(default="fifo")
    related_check_id: str | None = Field(default=None, max_length=80)
    include_sample_hops: bool = Field(
        default=True,
        description="If true, generates a deterministic synthetic multi-hop flow for the disputed amount.",
    )


class HoldDecisionRequest(BaseModel):
    action: Literal["approve_demo", "send_to_review", "reject"]
    reviewer_label: str = Field(default="Demo Reviewer", min_length=2, max_length=80)
    note: str = Field(default="", max_length=400)
    idempotency_key: str | None = Field(default=None, min_length=4, max_length=100)


class ErrorResponse(BaseModel):
    error: str
    detail: str
    status_code: int
    context: dict[str, Any] = Field(default_factory=dict)
