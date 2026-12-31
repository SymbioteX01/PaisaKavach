"""Unit tests for exact integer-paise money utilities."""

from decimal import Decimal
import pytest

from app.services.money import (
    allocate_proportionally,
    ensure_non_negative_paise,
    format_inr,
    rupees_to_paise,
)


def test_rupees_to_paise_exact():
    assert rupees_to_paise(10_000) == 1_000_000
    assert rupees_to_paise("₹10,000.50") == 1_000_050
    assert rupees_to_paise(Decimal("2.75")) == 275


def test_rupees_to_paise_rejects_float_and_bool():
    with pytest.raises(ValueError):
        rupees_to_paise(10.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        rupees_to_paise(True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        rupees_to_paise("10.123")


def test_ensure_non_negative_paise():
    assert ensure_non_negative_paise(0) == 0
    with pytest.raises(ValueError):
        ensure_non_negative_paise(-1)
    with pytest.raises(ValueError):
        ensure_non_negative_paise(10.0)  # type: ignore[arg-type]


def test_format_inr_indian_grouping():
    assert format_inr(1_000_000) == "₹10,000"
    assert format_inr(4_800_000) == "₹48,000"
    assert format_inr(5_000_000) == "₹50,000"
    assert format_inr(10_000_000) == "₹1,00,000"
    assert format_inr(250) == "₹2.50"
    assert format_inr(0) == "₹0"
    assert format_inr(-200_000) == "-₹2,000"


def test_allocate_proportionally_exact_sum():
    # Capped at sum(weights) when total_to_allocate > sum(weights)
    assert allocate_proportionally(100, [1, 1, 1]) == [1, 1, 1]
    # Exact largest-remainder split when sum(weights) >= total_to_allocate
    assert allocate_proportionally(100, [100, 100, 100]) == [34, 33, 33]
    assert sum(allocate_proportionally(1000, [200, 300, 500])) == 1000
    assert allocate_proportionally(500, [100, 100]) == [100, 100]
    assert allocate_proportionally(100, [0, 0]) == [0, 0]
