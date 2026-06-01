"""Integration-ish tests over the Ledger aggregate (changed code path)."""
import pytest

from ledger.store import Expense, Ledger


def test_single_expense_split_reconciles():
    led = Ledger()
    led.add(Expense(payer="alice", amount_cents=100, participants=["alice", "bob", "carol"]))
    net = led.net_balances()
    # The whole ledger must net to zero (no cents created or lost).
    assert sum(net.values()) == 0
    # alice paid 100, owes 34 -> +66; bob/carol owe 33 each -> -33
    assert net == {"alice": 66, "bob": -33, "carol": -33}


def test_multiple_expenses_net_to_zero():
    led = Ledger()
    led.add(Expense("alice", 1000, ["alice", "bob"]))
    led.add(Expense("bob", 333, ["alice", "bob", "carol"]))
    assert sum(led.net_balances().values()) == 0


def test_add_rejects_non_positive_amount():
    led = Ledger()
    with pytest.raises(ValueError):
        led.add(Expense("a", 0, ["a"]))


def test_add_rejects_empty_participants():
    led = Ledger()
    with pytest.raises(ValueError):
        led.add(Expense("a", 100, []))


def test_empty_ledger_has_no_balances():
    assert Ledger().net_balances() == {}
