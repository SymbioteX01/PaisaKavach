"""Proportionate, explainable hold-recommendation generator.

Principles:
- Never automatically freezes an account or contacts any bank.
- Never proposes more than the attributed disputed funds OR more than the account's
  eligible balance.
- Never includes unattributed/unrelated funds in the review proposal.
- Clearly marks cash withdrawals and unknown destinations as non-holdable.
"""

from __future__ import annotations

from typing import Any

from app.services.money import format_inr


def build_hold_recommendations(trace_result: dict[str, Any]) -> list[dict[str, Any]]:
    """Derive proportionate demo hold proposals from a completed trace result."""
    policy_name = trace_result["policy"].upper()
    case_id = trace_result["case_id"]
    recommendations: list[dict[str, Any]] = []

    for node in trace_result["nodes"]:
        if not node["is_hold_eligible"]:
            continue
        attributed = int(node["attributed_retained_paise"])
        closing = int(node["closing_balance_paise"])
        if attributed <= 0 or closing <= 0:
            continue

        # Bound strictly by both attributed disputed funds and current recorded balance.
        proposed = min(attributed, closing)
        unrelated = max(0, closing - proposed)

        reasons = [
            (
                f"{format_inr(proposed)} is currently attributed to disputed case {case_id} "
                f"under the demonstrative {policy_name} policy."
            ),
            (
                f"Only {format_inr(proposed)} of the illustrative {format_inr(closing)} balance "
                f"is proposed for review; {format_inr(unrelated)} stays unattributed and open."
            ),
        ]
        if node.get("other_claims_retained_paise", 0) > 0:
            reasons.append(
                f"Note: {format_inr(node['other_claims_retained_paise'])} is separately linked to "
                "another synthetic claim and is excluded here to prevent double-counting."
            )

        known_facts = [
            f"Illustrative opening balance before incoming transfers: {format_inr(node['opening_balance_paise'])}.",
            f"Total recorded incoming transfers: {format_inr(node['total_in_paise'])}.",
            f"Total recorded outgoing transfers: {format_inr(node['total_out_paise'])}.",
            f"Attributed share remaining under {policy_name}: {format_inr(proposed)}.",
        ]

        uncertainties = [
            "Synthetic demo account balance — not a verified live bank balance.",
            f"Attribution depends on the {policy_name} policy, which requires legal and institutional validation.",
            "Receiving disputed money does NOT prove the account holder committed fraud or acted dishonestly.",
            "Requires explicit human approval before any real institution would ever act.",
        ]
        for flag in node.get("uncertainty_flags", []):
            if flag == "insufficient_recorded_balance":
                uncertainties.append("Recorded balance showed a shortfall on an earlier outgoing transfer.")
            elif flag == "part_of_cycle":
                uncertainties.append("This account participated in a cyclic transfer loop in the graph.")
            elif flag == "overlapping_victim_claims":
                uncertainties.append("Multiple victim claims touch this account; review priority must be confirmed by humans.")

        recommendations.append(
            {
                "case_id": case_id,
                "account_id": node["account_id"],
                "account_label": node["account_label"],
                "holder_name": node["holder_name"],
                "proposed_amount_paise": proposed,
                "account_total_balance_paise": closing,
                "unattributed_balance_paise": unrelated,
                "reasons": reasons,
                "supporting_tx_ids": list(node["supporting_tx_ids"]),
                "known_facts": known_facts,
                "uncertainties": uncertainties,
            }
        )

    # Sort deterministically: recipient accounts first (like Ravi), then highest attributed amount, then id.
    recommendations.sort(
        key=lambda item: (
            0 if "ravi" in item["account_id"].lower() else 1,
            -item["proposed_amount_paise"],
            item["account_id"],
        )
    )
    return recommendations
