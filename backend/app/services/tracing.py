"""Exact-paise, NetworkX-backed money-flow tracing engine.

Core guarantees:
1. All accounting uses integer paise — zero floating-point arithmetic.
2. Zero double-counting: retained + withdrawn + unresolved == disputed_amount_paise
   for every single case (never exceeds disputed_amount_paise).
3. Deterministic tie-breaking for equal timestamps:
   (occurred_at_iso_utc, transaction_reference, tx_id).
4. Explicit configurable AttributionPolicy interface (FIFO default, ProRata optional).
   Neither policy claims to be universally legally binding; institutional & legal
   validation is required for real deployments.
5. Handles cycles, repeated accounts, partial transfers, missing accounts,
   insufficient balances, duplicate transaction IDs, transfers exceeding attributed
   funds, external/cash exits, and overlapping victim claims.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal, Protocol

import networkx as nx

from app.services.money import allocate_proportionally, ensure_non_negative_paise, ensure_positive_paise

PolicyName = Literal["fifo", "pro_rata"]

EXTERNAL_DEST_TYPES = {"cash_withdrawal", "external_exit"}


@dataclass(frozen=True)
class AccountSnapshot:
    id: str
    holder_name: str
    account_label: str
    account_type: str  # victim | intermediary | recipient | cash_withdrawal | external_exit | unknown
    opening_balance_paise: int
    is_hold_eligible: bool = True


@dataclass(frozen=True)
class TransactionRecord:
    id: str
    from_account_id: str
    to_account_id: str | None
    amount_paise: int
    occurred_at: datetime
    transaction_reference: str
    destination_type: str = "account"  # account | cash_withdrawal | external_exit | unknown
    case_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DisputedClaim:
    case_id: str
    victim_account_id: str
    disputed_amount_paise: int
    origin_transaction_id: str | None = None
    priority_timestamp: datetime | None = None


@dataclass
class _Lot:
    """One fungible slice of funds sitting in an account queue."""

    claim_id: str | None  # None = untainted / unrelated balance
    amount_paise: int
    hop: int
    path_tx_ids: tuple[str, ...]
    origin_tx_id: str | None


class AttributionPolicy(Protocol):
    name: PolicyName
    description: str

    def draw(self, lots: deque[_Lot], amount_paise: int) -> list[_Lot]:
        """Remove up to amount_paise from an account's lots deterministically."""


class FIFOAttributionPolicy:
    """First-In, First-Out demonstrative attribution policy."""

    name: PolicyName = "fifo"
    description = (
        "First-In, First-Out (FIFO) demonstrative policy: earliest funds received "
        "by an account are treated as leaving first. Institutional and legal review "
        "is required to validate any real-world attribution policy."
    )

    def draw(self, lots: deque[_Lot], amount_paise: int) -> list[_Lot]:
        remaining = amount_paise
        drawn: list[_Lot] = []
        while remaining > 0 and lots:
            head = lots[0]
            take = min(head.amount_paise, remaining)
            drawn.append(
                _Lot(
                    claim_id=head.claim_id,
                    amount_paise=take,
                    hop=head.hop,
                    path_tx_ids=head.path_tx_ids,
                    origin_tx_id=head.origin_tx_id,
                )
            )
            if take == head.amount_paise:
                lots.popleft()
            else:
                head.amount_paise -= take
            remaining -= take
        return drawn


class ProRataAttributionPolicy:
    """Pro-rata (proportional) demonstrative attribution policy."""

    name: PolicyName = "pro_rata"
    description = (
        "Pro-rata demonstrative policy: outgoing transfers draw proportionally from "
        "all currently sitting funds (disputed and unrelated) using exact integer "
        "largest-remainder arithmetic. Requires institutional and legal validation."
    )

    def draw(self, lots: deque[_Lot], amount_paise: int) -> list[_Lot]:
        if amount_paise <= 0 or not lots:
            return []
        lot_list = list(lots)
        weights = [lot.amount_paise for lot in lot_list]
        takes = allocate_proportionally(amount_paise, weights)
        drawn: list[_Lot] = []
        remaining_lots: deque[_Lot] = deque()
        for lot, take in zip(lot_list, takes):
            if take > 0:
                drawn.append(
                    _Lot(
                        claim_id=lot.claim_id,
                        amount_paise=take,
                        hop=lot.hop,
                        path_tx_ids=lot.path_tx_ids,
                        origin_tx_id=lot.origin_tx_id,
                    )
                )
            left = lot.amount_paise - take
            if left > 0:
                remaining_lots.append(
                    _Lot(
                        claim_id=lot.claim_id,
                        amount_paise=left,
                        hop=lot.hop,
                        path_tx_ids=lot.path_tx_ids,
                        origin_tx_id=lot.origin_tx_id,
                    )
                )
        lots.clear()
        lots.extend(remaining_lots)
        return drawn


def get_attribution_policy(policy_name: PolicyName = "fifo") -> AttributionPolicy:
    if policy_name == "fifo":
        return FIFOAttributionPolicy()
    if policy_name == "pro_rata":
        return ProRataAttributionPolicy()
    raise ValueError(f"Unsupported attribution policy: {policy_name!r}")


def _to_utc_iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _tx_sort_key(tx: TransactionRecord) -> tuple[str, str, str]:
    return (_to_utc_iso(tx.occurred_at), tx.transaction_reference, tx.id)


def trace_case_funds(
    *,
    primary_claim: DisputedClaim,
    accounts: list[AccountSnapshot],
    transactions: list[TransactionRecord],
    overlapping_claims: list[DisputedClaim] | None = None,
    policy_name: PolicyName = "fifo",
) -> dict[str, Any]:
    """Trace disputed funds from primary_claim through time-ordered transactions.

    Supports overlapping claims sharing the same account ledger so no rupee is ever
    counted for two victims simultaneously.
    """
    ensure_positive_paise(primary_claim.disputed_amount_paise, "disputed_amount_paise")
    policy = get_attribution_policy(policy_name)

    all_claims = [primary_claim] + (overlapping_claims or [])
    claim_by_id: dict[str, DisputedClaim] = {c.case_id: c for c in all_claims}
    if len(claim_by_id) != len(all_claims):
        raise ValueError("Duplicate case_id found in claims list.")

    # Index known accounts. Missing accounts are handled explicitly as unknown nodes.
    account_map: dict[str, AccountSnapshot] = {}
    for acc in accounts:
        ensure_non_negative_paise(acc.opening_balance_paise, f"opening_balance_paise[{acc.id}]")
        account_map[acc.id] = acc

    def ensure_account(account_id: str, fallback_type: str = "unknown") -> AccountSnapshot:
        if account_id not in account_map:
            account_map[account_id] = AccountSnapshot(
                id=account_id,
                holder_name=f"Unknown Account ({account_id})",
                account_label=f"Unknown ({account_id})",
                account_type=fallback_type,
                opening_balance_paise=0,
                is_hold_eligible=False,
            )
            warnings.append(
                f"Account '{account_id}' is missing from the account directory; marked as unknown."
            )
        return account_map[account_id]

    warnings: list[str] = []
    seen_tx_ids: set[str] = set()
    unique_txs: list[TransactionRecord] = []

    # Sort deterministically by UTC timestamp, reference, and transaction ID.
    for tx in sorted(transactions, key=_tx_sort_key):
        ensure_positive_paise(tx.amount_paise, f"transaction[{tx.id}].amount_paise")
        if tx.id in seen_tx_ids:
            warnings.append(f"Duplicate transaction ID '{tx.id}' ignored during trace.")
            continue
        seen_tx_ids.add(tx.id)
        unique_txs.append(tx)

    # Track per-account lot queues, totals, and shortfalls.
    lots_by_account: dict[str, deque[_Lot]] = {}
    total_in_by_acc: dict[str, int] = {}
    total_out_by_acc: dict[str, int] = {}
    tainted_in_by_acc: dict[str, int] = {}
    tainted_out_by_acc: dict[str, int] = {}
    shortfall_by_acc: dict[str, int] = {}
    supporting_txs_by_acc: dict[str, set[str]] = {}
    min_hop_by_acc: dict[str, int] = {}
    contention_events: list[dict[str, Any]] = []
    unresolved_events: list[dict[str, Any]] = []
    edge_records: list[dict[str, Any]] = []
    cycle_detected = False

    def init_acc(acc_id: str, fallback_type: str = "unknown") -> None:
        acc = ensure_account(acc_id, fallback_type)
        if acc_id not in lots_by_account:
            q: deque[_Lot] = deque()
            if acc.opening_balance_paise > 0:
                q.append(
                    _Lot(
                        claim_id=None,
                        amount_paise=acc.opening_balance_paise,
                        hop=0,
                        path_tx_ids=(),
                        origin_tx_id=None,
                    )
                )
            lots_by_account[acc_id] = q
            total_in_by_acc[acc_id] = 0
            total_out_by_acc[acc_id] = 0
            tainted_in_by_acc[acc_id] = 0
            tainted_out_by_acc[acc_id] = 0
            shortfall_by_acc[acc_id] = 0
            supporting_txs_by_acc[acc_id] = set()

    # Initialize all known accounts first.
    for acc_id in list(account_map.keys()):
        init_acc(acc_id)

    # Track which claims still need their origin seed injected (by explicit origin_tx_id or first tx from victim).
    seeded_claims: set[str] = set()
    origin_tx_to_claim: dict[str, DisputedClaim] = {}
    for claim in all_claims:
        init_acc(claim.victim_account_id, fallback_type="victim")
        if claim.origin_transaction_id:
            origin_tx_to_claim[claim.origin_transaction_id] = claim

    # Unseeded origin amount remaining per claim if victim has no outgoing origin tx yet.
    claim_unseeded_remaining: dict[str, int] = {c.case_id: c.disputed_amount_paise for c in all_claims}

    # Build NetworkX directed graph for topology & cycle detection.
    nx_graph = nx.DiGraph()
    for acc_id, acc in account_map.items():
        nx_graph.add_node(acc_id, label=acc.account_label, account_type=acc.account_type)

    # Process transactions chronologically.
    for tx in unique_txs:
        init_acc(tx.from_account_id)
        if tx.to_account_id is not None:
            dest_fallback = tx.destination_type if tx.destination_type in EXTERNAL_DEST_TYPES else "unknown"
            init_acc(tx.to_account_id, fallback_type=dest_fallback)
        else:
            # Missing destination account -> explicit unresolved sink node.
            sink_id = f"__unresolved__{tx.id}"
            account_map[sink_id] = AccountSnapshot(
                id=sink_id,
                holder_name="Missing Destination Account",
                account_label="Unknown destination",
                account_type="unknown",
                opening_balance_paise=0,
                is_hold_eligible=False,
            )
            init_acc(sink_id, fallback_type="unknown")
            warnings.append(
                f"Transaction '{tx.transaction_reference}' ({tx.id}) has no destination account; "
                "attributed funds are marked unresolved."
            )

        dest_id = tx.to_account_id if tx.to_account_id is not None else f"__unresolved__{tx.id}"
        dest_account = account_map[dest_id]
        nx_graph.add_edge(tx.from_account_id, dest_id, tx_id=tx.id, amount_paise=tx.amount_paise)

        # If this tx matches a claim's explicit origin transaction, tag those exact funds as that claim.
        direct_claim: DisputedClaim | None = origin_tx_to_claim.get(tx.id)
        if direct_claim is None and tx.case_id in claim_by_id:
            candidate = claim_by_id[tx.case_id]
            if candidate.origin_transaction_id is None and candidate.case_id not in seeded_claims:
                if tx.from_account_id == candidate.victim_account_id:
                    direct_claim = candidate

        moved_lots: list[_Lot] = []

        if direct_claim is not None and direct_claim.case_id not in seeded_claims:
            # Tag up to min(tx.amount, disputed_amount) as this claim's disputed origin flow.
            tag_amount = min(tx.amount_paise, claim_unseeded_remaining[direct_claim.case_id])
            unrelated_amount = tx.amount_paise - tag_amount
            available_in_victim = sum(lot.amount_paise for lot in lots_by_account[tx.from_account_id])
            if available_in_victim < tx.amount_paise:
                shortfall = tx.amount_paise - available_in_victim
                shortfall_by_acc[tx.from_account_id] += shortfall
                warnings.append(
                    f"Account '{tx.from_account_id}' had insufficient recorded opening balance "
                    f"for transaction '{tx.transaction_reference}' (shortfall tracked explicitly)."
                )
            # Drain victim's queue strictly without going negative.
            policy.draw(lots_by_account[tx.from_account_id], min(available_in_victim, tx.amount_paise))
            moved_lots.append(
                _Lot(
                    claim_id=direct_claim.case_id,
                    amount_paise=tag_amount,
                    hop=1,
                    path_tx_ids=(tx.id,),
                    origin_tx_id=tx.id,
                )
            )
            if unrelated_amount > 0:
                moved_lots.append(
                    _Lot(
                        claim_id=None,
                        amount_paise=unrelated_amount,
                        hop=0,
                        path_tx_ids=(),
                        origin_tx_id=None,
                    )
                )
            claim_unseeded_remaining[direct_claim.case_id] -= tag_amount
            if claim_unseeded_remaining[direct_claim.case_id] == 0:
                seeded_claims.add(direct_claim.case_id)
            else:
                seeded_claims.add(direct_claim.case_id)
                warnings.append(
                    f"Origin transaction '{tx.transaction_reference}' carried less than the claimed "
                    f"disputed amount for case '{direct_claim.case_id}'; remainder stays at source."
                )
        else:
            src_queue = lots_by_account[tx.from_account_id]
            available = sum(lot.amount_paise for lot in src_queue)
            if available < tx.amount_paise:
                shortfall = tx.amount_paise - available
                shortfall_by_acc[tx.from_account_id] += shortfall
                warnings.append(
                    f"Insufficient tracked balance in '{tx.from_account_id}' for '{tx.transaction_reference}' "
                    f"(missing {shortfall} paise). No funds were fabricated."
                )
                drawn = policy.draw(src_queue, available)
                if shortfall > 0:
                    drawn.append(
                        _Lot(
                            claim_id=None,
                            amount_paise=shortfall,
                            hop=0,
                            path_tx_ids=(),
                            origin_tx_id=None,
                        )
                    )
            else:
                drawn = policy.draw(src_queue, tx.amount_paise)

            for lot in drawn:
                if lot.claim_id is not None:
                    # Detect cycle: tx already traversed in this lot's lineage or revisited account.
                    if tx.from_account_id == dest_id or len(lot.path_tx_ids) > 25:
                        cycle_detected = True
                    moved_lots.append(
                        _Lot(
                            claim_id=lot.claim_id,
                            amount_paise=lot.amount_paise,
                            hop=lot.hop + 1,
                            path_tx_ids=lot.path_tx_ids + (tx.id,),
                            origin_tx_id=lot.origin_tx_id,
                        )
                    )
                else:
                    moved_lots.append(lot)

        # Deliver moved lots to destination queue & accumulate edge metrics.
        primary_tainted_on_edge = 0
        other_claims_on_edge = 0
        unrelated_on_edge = 0
        edge_hops: list[int] = []

        for lot in moved_lots:
            lots_by_account[dest_id].append(lot)
            if lot.claim_id == primary_claim.case_id:
                primary_tainted_on_edge += lot.amount_paise
                edge_hops.append(lot.hop)
            elif lot.claim_id is not None:
                other_claims_on_edge += lot.amount_paise
            else:
                unrelated_on_edge += lot.amount_paise

        total_out_by_acc[tx.from_account_id] += tx.amount_paise
        total_in_by_acc[dest_id] += tx.amount_paise

        if primary_tainted_on_edge > 0:
            # Track victim source separately so we don't double count victim's send as retained.
            if tx.from_account_id != primary_claim.victim_account_id:
                tainted_out_by_acc[tx.from_account_id] += primary_tainted_on_edge
            tainted_in_by_acc[dest_id] += primary_tainted_on_edge
            supporting_txs_by_acc[tx.from_account_id].add(tx.id)
            supporting_txs_by_acc[dest_id].add(tx.id)
            edge_hop = min(edge_hops) if edge_hops else 1
            if dest_id not in min_hop_by_acc or edge_hop < min_hop_by_acc[dest_id]:
                min_hop_by_acc[dest_id] = edge_hop
        else:
            edge_hop = 0

        if primary_tainted_on_edge > 0 and other_claims_on_edge > 0:
            contention_events.append(
                {
                    "tx_id": tx.id,
                    "transaction_reference": tx.transaction_reference,
                    "from_account_id": tx.from_account_id,
                    "to_account_id": dest_id,
                    "primary_claim_paise": primary_tainted_on_edge,
                    "other_claims_paise": other_claims_on_edge,
                }
            )

        if primary_tainted_on_edge > 0 and dest_account.account_type == "unknown":
            unresolved_events.append(
                {
                    "tx_id": tx.id,
                    "account_id": dest_id,
                    "amount_paise": primary_tainted_on_edge,
                    "reason": "Missing or unknown destination account record.",
                }
            )

        edge_records.append(
            {
                "tx_id": tx.id,
                "transaction_reference": tx.transaction_reference,
                "from_account_id": tx.from_account_id,
                "to_account_id": dest_id,
                "destination_type": dest_account.account_type,
                "amount_paise": tx.amount_paise,
                "traced_amount_paise": primary_tainted_on_edge,
                "other_claims_amount_paise": other_claims_on_edge,
                "unrelated_amount_paise": unrelated_on_edge,
                "occurred_at": _to_utc_iso(tx.occurred_at),
                "is_traced": primary_tainted_on_edge > 0,
                "hop": edge_hop,
            }
        )

    # Check graph-level cycles using NetworkX (catches A -> B -> A cycles!).
    cycles = list(nx.simple_cycles(nx_graph))
    if cycles:
        cycle_detected = True
        warnings.append(
            f"Detected {len(cycles)} cycle(s) in the transaction graph; FIFO/lot tracking prevented double-counting."
        )

    # Check if victim still holds any unseeded disputed remainder (e.g., partial or no outgoing tx yet).
    untraced_at_source_paise = claim_unseeded_remaining[primary_claim.case_id]
    if untraced_at_source_paise > 0:
        warnings.append(
            f"{untraced_at_source_paise} paise of the claimed disputed amount has no matching "
            "outgoing transaction from the source account."
        )

    # Aggregate final sitting balances per account (never double-counting overlapping claims!).
    nodes: list[dict[str, Any]] = []
    retained_in_accounts_paise = 0
    withdrawn_cash_paise = 0
    unresolved_paise = untraced_at_source_paise
    hold_eligible_total_paise = 0
    max_hop = 0

    for acc_id, acc in account_map.items():
        # Skip accounts that never interacted with primary claim unless they are primary victim or known.
        acc_queue = lots_by_account[acc_id]
        total_closing = sum(lot.amount_paise for lot in acc_queue)
        primary_sitting = sum(lot.amount_paise for lot in acc_queue if lot.claim_id == primary_claim.case_id)
        other_claims_sitting = sum(
            lot.amount_paise for lot in acc_queue if lot.claim_id is not None and lot.claim_id != primary_claim.case_id
        )
        unrelated_sitting = sum(lot.amount_paise for lot in acc_queue if lot.claim_id is None)

        if acc.account_type in EXTERNAL_DEST_TYPES:
            category = "withdrawn"
            withdrawn_cash_paise += primary_sitting
            proposed_hold_paise = 0
        elif acc.account_type == "unknown":
            category = "unresolved"
            unresolved_paise += primary_sitting
            proposed_hold_paise = 0
        elif acc_id == primary_claim.victim_account_id:
            category = "source"
            retained_in_accounts_paise += primary_sitting
            proposed_hold_paise = 0
        else:
            category = "retained" if primary_sitting > 0 else "passed_through"
            retained_in_accounts_paise += primary_sitting
            eligible_balance = min(primary_sitting, total_closing) if acc.is_hold_eligible else 0
            proposed_hold_paise = eligible_balance
            hold_eligible_total_paise += proposed_hold_paise

        hop_depth = min_hop_by_acc.get(acc_id, 0)
        if hop_depth > max_hop:
            max_hop = hop_depth

        if (
            acc_id == primary_claim.victim_account_id
            or total_in_by_acc[acc_id] > 0
            or total_out_by_acc[acc_id] > 0
            or primary_sitting > 0
        ):
            uncertainty_flags: list[str] = []
            if shortfall_by_acc[acc_id] > 0:
                uncertainty_flags.append("insufficient_recorded_balance")
            if acc.account_type == "unknown":
                uncertainty_flags.append("missing_account_data")
            if acc.account_type in EXTERNAL_DEST_TYPES:
                uncertainty_flags.append("external_exit_non_freezeable")
            if other_claims_sitting > 0:
                uncertainty_flags.append("overlapping_victim_claims")
            if cycle_detected and acc_id in {node for cyc in cycles for node in cyc}:
                uncertainty_flags.append("part_of_cycle")

            nodes.append(
                {
                    "account_id": acc_id,
                    "holder_name": acc.holder_name,
                    "account_label": acc.account_label,
                    "account_type": acc.account_type,
                    "category": category,
                    "opening_balance_paise": acc.opening_balance_paise,
                    "closing_balance_paise": total_closing,
                    "total_in_paise": total_in_by_acc[acc_id],
                    "total_out_paise": total_out_by_acc[acc_id],
                    "attributed_in_paise": tainted_in_by_acc[acc_id],
                    "attributed_out_paise": tainted_out_by_acc[acc_id],
                    "attributed_retained_paise": primary_sitting,
                    "other_claims_retained_paise": other_claims_sitting,
                    "unrelated_balance_paise": unrelated_sitting,
                    "proposed_hold_paise": proposed_hold_paise,
                    "is_hold_eligible": acc.is_hold_eligible
                    and acc.account_type not in EXTERNAL_DEST_TYPES
                    and acc.account_type != "unknown"
                    and acc_id != primary_claim.victim_account_id,
                    "hop": hop_depth,
                    "shortfall_paise": shortfall_by_acc[acc_id],
                    "uncertainty_flags": uncertainty_flags,
                    "supporting_tx_ids": sorted(supporting_txs_by_acc[acc_id]),
                }
            )

    total_accounted_paise = retained_in_accounts_paise + withdrawn_cash_paise + unresolved_paise
    assert total_accounted_paise <= primary_claim.disputed_amount_paise, (
        f"Invariant violation: accounted {total_accounted_paise} > disputed {primary_claim.disputed_amount_paise}"
    )

    if total_accounted_paise < primary_claim.disputed_amount_paise:
        # Surface any unexplained gap explicitly instead of fabricating links.
        gap = primary_claim.disputed_amount_paise - total_accounted_paise
        unresolved_paise += gap
        total_accounted_paise += gap
        warnings.append(f"{gap} paise could not be located from available records.")

    # Deterministic node ordering: victim first, then hop, then account_id.
    nodes.sort(key=lambda n: (0 if n["account_id"] == primary_claim.victim_account_id else 1, n["hop"], n["account_id"]))

    status = "complete"
    if unresolved_paise > 0:
        status = "partial_unresolved"
    elif cycle_detected:
        status = "complete_with_cycle"

    return {
        "case_id": primary_claim.case_id,
        "policy": policy.name,
        "policy_description": policy.description,
        "status": status,
        "disputed_amount_paise": primary_claim.disputed_amount_paise,
        "retained_in_accounts_paise": retained_in_accounts_paise,
        "hold_eligible_total_paise": hold_eligible_total_paise,
        "withdrawn_cash_paise": withdrawn_cash_paise,
        "unresolved_paise": unresolved_paise,
        "untraced_at_source_paise": untraced_at_source_paise,
        "total_accounted_paise": total_accounted_paise,
        "max_hop": max_hop,
        "cycle_detected": cycle_detected,
        "cycles": cycles,
        "nodes": nodes,
        "edges": edge_records,
        "contention_events": contention_events,
        "unresolved_events": unresolved_events,
        "warnings": warnings,
        "facts_note": (
            "VERIFIED DEMO FACTS: Calculations are exact integer-paise results over the "
            "stored synthetic transactions. Attribution reflects the configured policy "
            "and is NOT a legal finding of guilt."
        ),
    }
