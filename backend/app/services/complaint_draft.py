"""Generates a plain-language DRAFT incident summary for user review.

Never files a real police complaint, bank dispute, or cybercrime report.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.services.money import format_inr


def generate_complaint_draft(
    *,
    case_id: str,
    title: str,
    victim_name: str,
    trace_result: dict[str, Any],
    holds: list[dict[str, Any]],
) -> dict[str, Any]:
    generated_at = datetime.now(timezone.utc).isoformat()
    disputed = format_inr(trace_result["disputed_amount_paise"])
    retained = format_inr(trace_result["retained_in_accounts_paise"])
    withdrawn = format_inr(trace_result["withdrawn_cash_paise"])
    unresolved = format_inr(trace_result["unresolved_paise"])

    lines: list[str] = [
        "=== DRAFT INCIDENT SUMMARY (NOT FILED) ===",
        "Prepared by PaisaKavach Demo Prototype for review only.",
        "This document has NOT been sent to any bank, police station, or government portal.",
        "",
        f"Case ID: {case_id}",
        f"Title: {title}",
        f"Generated (UTC): {generated_at}",
        f"Reporter (Synthetic Demo): {victim_name}",
        f"Disputed Amount: {disputed}",
        f"Attribution Policy Used (Demo): {trace_result['policy'].upper()}",
        "",
        "--- SUMMARY OF TRACED FLOW ---",
        f"- Identifiable in accounts (may be reviewed): {retained}",
        f"- Withdrawn as cash / external exit (cannot be held in account): {withdrawn}",
        f"- Unresolved / missing records: {unresolved}",
        f"- Total accounted: {format_inr(trace_result['total_accounted_paise'])} (no double-counting)",
        "",
        "--- TRANSACTION TIMELINE (SYNTHETIC DEMO DATA) ---",
    ]
    for idx, edge in enumerate(trace_result["edges"], start=1):
        lines.append(
            f"{idx}. [{edge['occurred_at']}] Ref {edge['transaction_reference']}: "
            f"{edge['from_account_id']} -> {edge['to_account_id']} | "
            f"Transfer: {format_inr(edge['amount_paise'])} | "
            f"Attributed to case: {format_inr(edge['traced_amount_paise'])}"
        )

    lines.append("")
    lines.append("--- PROPORTIONATE REVIEW PROPOSALS (DEMO) ---")
    if holds:
        for hold in holds:
            lines.append(
                f"- {hold['account_label']} ({hold['account_id']}): Proposed {format_inr(hold['proposed_amount_paise'])} "
                f"out of {format_inr(hold['account_total_balance_paise'])} illustrative balance | Status: {hold['status']}"
            )
    else:
        lines.append("- No eligible hold proposals generated.")

    lines.extend(
        [
            "",
            "--- IMPORTANT HONESTY & NEXT STEPS ---",
            "- Receiving disputed money does not prove an account holder committed fraud.",
            "- Verify all transaction UTRs/references against your real bank statements.",
            "- In a real Indian fraud incident, contact your bank immediately and use official channels",
            "  such as the National Cyber Crime Helpline (1930) or cybercrime.gov.in.",
            "=== END OF DRAFT ===",
        ]
    )

    return {
        "case_id": case_id,
        "status": "draft_only_not_filed",
        "generated_at": generated_at,
        "headline": "Draft complaint summary ready for review",
        "disclaimer": (
            "Draft only — NOT submitted to any bank, police department, or portal. "
            "Replace synthetic demo records with verified bank statements before using officially."
        ),
        "text": "\n".join(lines),
    }
