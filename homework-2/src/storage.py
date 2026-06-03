"""In-memory ticket store."""
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Optional
from uuid import UUID

from .models import Category, Priority, Status, Ticket


class TicketStore:
    def __init__(self) -> None:
        self._items: Dict[UUID, Ticket] = {}

    def add(self, ticket: Ticket) -> Ticket:
        self._items[ticket.id] = ticket
        return ticket

    def get(self, ticket_id: UUID) -> Optional[Ticket]:
        return self._items.get(ticket_id)

    def all(self) -> List[Ticket]:
        return list(self._items.values())

    def delete(self, ticket_id: UUID) -> bool:
        return self._items.pop(ticket_id, None) is not None

    def update(self, ticket: Ticket) -> Ticket:
        ticket.updated_at = datetime.now(timezone.utc)
        self._items[ticket.id] = ticket
        return ticket

    def filter(
        self,
        category: Optional[Category] = None,
        priority: Optional[Priority] = None,
        status: Optional[Status] = None,
        customer_id: Optional[str] = None,
        assigned_to: Optional[str] = None,
    ) -> List[Ticket]:
        result: Iterable[Ticket] = self._items.values()
        if category is not None:
            result = (t for t in result if t.category == category)
        if priority is not None:
            result = (t for t in result if t.priority == priority)
        if status is not None:
            result = (t for t in result if t.status == status)
        if customer_id is not None:
            result = (t for t in result if t.customer_id == customer_id)
        if assigned_to is not None:
            result = (t for t in result if t.assigned_to == assigned_to)
        return list(result)

    def reset(self) -> None:
        self._items.clear()


store = TicketStore()
