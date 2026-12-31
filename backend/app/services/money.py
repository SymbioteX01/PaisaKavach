"""Exact integer-paise money utilities for PaisaKavach.

All financial math in PaisaKavach uses integer paise (1 INR = 100 paise)
to avoid binary floating-point rounding errors.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

PAISE_PER_RUPEE = 100


def ensure_non_negative_paise(amount_paise: int, field_name: str = "amount_paise") -> int:
    """Validate that a value is an exact integer (not bool or float) and >= 0."""
    if isinstance(amount_paise, bool) or not isinstance(amount_paise, int):
        raise ValueError(f"{field_name} must be an exact integer number of paise.")
    if amount_paise < 0:
        raise ValueError(f"{field_name} cannot be negative (got {amount_paise}).")
    return amount_paise


def ensure_positive_paise(amount_paise: int, field_name: str = "amount_paise") -> int:
    """Validate that a value is an exact integer > 0."""
    value = ensure_non_negative_paise(amount_paise, field_name)
    if value == 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    return value


def rupees_to_paise(rupees: int | str | Decimal) -> int:
    """Convert an exact rupee representation (int, str, or Decimal) to integer paise.

    Explicitly rejects binary float inputs to prevent silent precision drift.
    """
    if isinstance(rupees, (bool, float)):
        raise ValueError("Use int, str, or Decimal instead of float for rupee conversion.")
    try:
        dec = Decimal(str(rupees).strip().replace(",", "").replace("₹", ""))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid rupee amount: {rupees!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"Rupee amount must be finite: {rupees!r}")
    paise_dec = (dec * PAISE_PER_RUPEE).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    paise = int(paise_dec)
    if dec * PAISE_PER_RUPEE != paise_dec:
        raise ValueError(f"Rupee amount has sub-paise precision: {rupees!r}")
    return paise


def _format_indian_integer(value: int) -> str:
    """Format a non-negative integer using Indian digit grouping (e.g., 1,00,000)."""
    digits = str(value)
    if len(digits) <= 3:
        return digits
    last_three = digits[-3:]
    rest = digits[:-3]
    groups: list[str] = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    groups.reverse()
    return f"{','.join(groups)},{last_three}"


def format_inr(amount_paise: int, *, include_symbol: bool = True, force_paise: bool = False) -> str:
    """Format integer paise into Indian rupee notation (e.g., ₹10,000 or ₹2.50)."""
    if isinstance(amount_paise, bool) or not isinstance(amount_paise, int):
        raise ValueError("amount_paise must be an exact integer.")
    sign = "-" if amount_paise < 0 else ""
    abs_paise = abs(amount_paise)
    rupees, paise = divmod(abs_paise, PAISE_PER_RUPEE)
    formatted_rupees = _format_indian_integer(rupees)
    symbol = "₹" if include_symbol else ""
    if force_paise or paise != 0:
        return f"{sign}{symbol}{formatted_rupees}.{paise:02d}"
    return f"{sign}{symbol}{formatted_rupees}"


def allocate_proportionally(total_to_allocate: int, weights: list[int]) -> list[int]:
    """Deterministically allocate integer paise proportionally using largest-remainder.

    Guarantees sum(result) == min(total_to_allocate, sum(weights)) when sum(weights) > 0,
    with zero floating-point arithmetic. Ties break by earlier index.
    """
    ensure_non_negative_paise(total_to_allocate, "total_to_allocate")
    if not weights:
        return []
    for i, w in enumerate(weights):
        ensure_non_negative_paise(w, f"weights[{i}]")
    weight_sum = sum(weights)
    if weight_sum == 0 or total_to_allocate == 0:
        return [0 for _ in weights]
    target = min(total_to_allocate, weight_sum)
    # Integer floor division + exact remainder numerator (target * w) % weight_sum
    quotients = [(target * w) // weight_sum for w in weights]
    remainders = [((target * w) % weight_sum, -idx) for idx, w in enumerate(weights)]
    leftover = target - sum(quotients)
    if leftover > 0:
        order = sorted(range(len(weights)), key=lambda idx: remainders[idx], reverse=True)
        for idx in order[:leftover]:
            quotients[idx] += 1
    return quotients
