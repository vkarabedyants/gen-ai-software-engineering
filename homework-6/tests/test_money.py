"""Unit tests for common.money — strict money parsing and ISO 4217 currency."""

from __future__ import annotations

from decimal import Decimal

import pytest

from common.money import (
    MoneyError,
    format_money,
    is_valid_currency,
    parse_money,
    quantize_money,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("0", Decimal("0.00")),
        ("1500", Decimal("1500.00")),
        ("1500.00", Decimal("1500.00")),
        ("9999.99", Decimal("9999.99")),
        ("-100.00", Decimal("-100.00")),
    ],
)
def test_parse_money_valid(raw, expected):
    assert parse_money(raw) == expected
    assert parse_money(raw).as_tuple().exponent == -2  # always 2 decimals


@pytest.mark.parametrize("bad", ["1,500", "12.3", "12.345", "", " 5 ", "1e3", "abc", "."])
def test_parse_money_rejects_malformed(bad):
    with pytest.raises(MoneyError):
        parse_money(bad)


@pytest.mark.parametrize("bad", [1500, 1500.0, None, Decimal("5")])
def test_parse_money_rejects_non_string(bad):
    with pytest.raises(MoneyError):
        parse_money(bad)


def test_quantize_round_half_up():
    assert quantize_money(Decimal("1.005")) == Decimal("1.01")
    assert quantize_money(Decimal("1.004")) == Decimal("1.00")
    assert quantize_money(Decimal("2.5")) == Decimal("2.50")


@pytest.mark.parametrize("code,ok", [("USD", True), ("EUR", True), ("GBP", True),
                                     ("JPY", True), ("XYZ", False), ("usd", False),
                                     ("", False), (None, False), (123, False)])
def test_is_valid_currency(code, ok):
    assert is_valid_currency(code) is ok


def test_format_money():
    assert format_money(Decimal("1500"), "USD") == "1500.00 USD"
