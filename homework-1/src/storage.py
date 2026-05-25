"""Simple in-memory storage for transactions."""
from datetime import datetime, timezone
from typing import Iterable, List, Optional

from .models import Transaction, TransactionType


def _as_utc(dt: datetime) -> datetime:
    """Normalize to tz-aware UTC. Naive input is treated as UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class TransactionStore:
    def __init__(self) -> None:
        self._items: List[Transaction] = []

    def add(self, tx: Transaction) -> Transaction:
        self._items.append(tx)
        return tx

    def reset(self) -> None:
        self._items.clear()

    def all(self) -> List[Transaction]:
        return list(self._items)

    def get(self, tx_id: str) -> Optional[Transaction]:
        for tx in self._items:
            if tx.id == tx_id:
                return tx
        return None

    def filter(
        self,
        account_id: Optional[str] = None,
        type_: Optional[TransactionType] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> List[Transaction]:
        result: Iterable[Transaction] = self._items
        if account_id is not None:
            result = (t for t in result if account_id in (t.fromAccount, t.toAccount))
        if type_ is not None:
            result = (t for t in result if t.type == type_)
        if date_from is not None:
            from_utc = _as_utc(date_from)
            result = (t for t in result if _as_utc(t.timestamp) >= from_utc)
        if date_to is not None:
            to_utc = _as_utc(date_to)
            result = (t for t in result if _as_utc(t.timestamp) <= to_utc)
        return list(result)


store = TransactionStore()
