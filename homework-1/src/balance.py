"""Balance computation derived from transactions in storage."""
from collections import defaultdict
from typing import Dict, List

from .models import Transaction, TransactionStatus, TransactionType


def compute_balances(transactions: List[Transaction]) -> Dict[str, Dict[str, float]]:
    """Return {accountId: {currency: balance}} aggregated across completed transactions."""
    balances: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))

    for tx in transactions:
        if tx.status != TransactionStatus.completed:
            continue
        amount = float(tx.amount)
        ccy = tx.currency
        if tx.type == TransactionType.deposit and tx.toAccount:
            balances[tx.toAccount][ccy] += amount
        elif tx.type == TransactionType.withdrawal and tx.fromAccount:
            balances[tx.fromAccount][ccy] -= amount
        elif tx.type == TransactionType.transfer:
            if tx.fromAccount:
                balances[tx.fromAccount][ccy] -= amount
            if tx.toAccount:
                balances[tx.toAccount][ccy] += amount

    return {acc: dict(by_ccy) for acc, by_ccy in balances.items()}


def balance_for(account_id: str, transactions: List[Transaction]) -> Dict[str, float]:
    return compute_balances(transactions).get(account_id, {})
