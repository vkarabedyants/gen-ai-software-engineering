"""Money math for the ledger.

All amounts are integer **cents** — never floats (money invariant).

Seeded defects (pre-pipeline) lived here:
  * BUG-1: ``split_evenly`` dropped remainder cents so shares did not sum to
    the total (money reconciliation failure).
  * BUG-2: ``largest_debtor`` crashed with ``ValueError`` on an empty mapping.

Both are fixed below; see context/bugs/001 for the before/after.
"""
from __future__ import annotations

from typing import Dict, List, Optional


def split_evenly(total_cents: int, n: int) -> List[int]:
    """Split ``total_cents`` across ``n`` people so the shares **sum exactly**
    to the total. The first ``remainder`` people absorb one extra cent.

    >>> split_evenly(100, 3)
    [34, 33, 33]
    >>> sum(split_evenly(100, 3))
    100
    """
    if not isinstance(total_cents, int) or isinstance(total_cents, bool):
        raise TypeError("total_cents must be an int number of cents")
    if n <= 0:
        raise ValueError("n must be a positive integer")
    base = total_cents // n
    remainder = total_cents - base * n
    return [base + (1 if i < remainder else 0) for i in range(n)]


def balances(paid: Dict[str, int], owed: Dict[str, int]) -> Dict[str, int]:
    """Net balance per person = paid − owed (in cents). Positive = is owed
    money; negative = owes money."""
    people = set(paid) | set(owed)
    return {p: paid.get(p, 0) - owed.get(p, 0) for p in sorted(people)}


def largest_debtor(net_balances: Dict[str, int]) -> Optional[str]:
    """Return the person who owes the most (most negative balance), or
    ``None`` when there are no balances. Empty input must not raise."""
    if not net_balances:
        return None
    return min(net_balances, key=net_balances.get)
