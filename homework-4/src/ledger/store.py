"""In-memory expense store and the aggregate balance computation."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from .calculator import balances, split_evenly


@dataclass
class Expense:
    payer: str
    amount_cents: int
    participants: List[str]
    description: str = ""


@dataclass
class Ledger:
    expenses: List[Expense] = field(default_factory=list)

    def add(self, expense: Expense) -> None:
        if expense.amount_cents <= 0:
            raise ValueError("expense amount must be positive")
        if not expense.participants:
            raise ValueError("expense needs at least one participant")
        self.expenses.append(expense)

    def net_balances(self) -> Dict[str, int]:
        paid: Dict[str, int] = {}
        owed: Dict[str, int] = {}
        for e in self.expenses:
            paid[e.payer] = paid.get(e.payer, 0) + e.amount_cents
            shares = split_evenly(e.amount_cents, len(e.participants))
            for person, share in zip(e.participants, shares):
                owed[person] = owed.get(person, 0) + share
        return balances(paid, owed)
