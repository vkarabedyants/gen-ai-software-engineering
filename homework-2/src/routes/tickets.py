"""Routes for /tickets."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, ValidationError

from ..classifier import classify
from ..importers import FORMAT_PARSERS, ImportParseError, detect_format
from ..models import Category, Priority, Status, Ticket, TicketCreate, TicketUpdate
from ..storage import store

router = APIRouter(prefix="/tickets", tags=["tickets"])


class ImportFailure(BaseModel):
    index: int
    error: str
    details: List[Dict[str, Any]] = []


class ImportSummary(BaseModel):
    total: int
    successful: int
    failed: int
    failures: List[ImportFailure]
    created_ids: List[str]


def _validation_failure(exc: ValidationError, index: int) -> ImportFailure:
    details = []
    for err in exc.errors():
        loc = [str(p) for p in err.get("loc", []) if p != "body"]
        field = ".".join(loc) if loc else "request"
        msg = err.get("msg", "Invalid value")
        if msg.startswith("Value error, "):
            msg = msg[len("Value error, "):]
        details.append({"field": field, "message": msg})
    return ImportFailure(index=index, error="Validation failed", details=details)


def _create_ticket(payload: TicketCreate, *, auto_classify: bool = False) -> Ticket:
    ticket = Ticket(**payload.model_dump())
    if auto_classify:
        cls = classify(ticket.subject, ticket.description, ticket_id=str(ticket.id))
        ticket.classification = cls
        if ticket.category is None:
            ticket.category = cls.category
        if ticket.priority is None:
            ticket.priority = cls.priority
    store.add(ticket)
    return ticket


@router.post("", status_code=status.HTTP_201_CREATED, response_model=Ticket)
def create_ticket(
    payload: TicketCreate,
    auto_classify: bool = Query(False, description="Run auto-classification on create"),
) -> Ticket:
    return _create_ticket(payload, auto_classify=auto_classify)


@router.post("/import", response_model=ImportSummary)
async def import_tickets(
    file: UploadFile = File(...),
    auto_classify: bool = Query(False),
) -> ImportSummary:
    fmt = detect_format(file.filename or "", file.content_type)
    if fmt is None:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Unknown file format",
                "details": [
                    {"field": "file", "message": "Filename must end with .csv, .json, or .xml"},
                ],
            },
        )
    content = await file.read()
    try:
        rows = FORMAT_PARSERS[fmt](content)
    except ImportParseError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "Malformed file", "details": [{"field": "file", "message": str(exc)}]},
        )

    successful = 0
    failures: List[ImportFailure] = []
    created_ids: List[str] = []
    for idx, row in enumerate(rows):
        try:
            payload = TicketCreate(**row)
        except ValidationError as exc:
            failures.append(_validation_failure(exc, idx))
            continue
        ticket = _create_ticket(payload, auto_classify=auto_classify)
        created_ids.append(str(ticket.id))
        successful += 1

    return ImportSummary(
        total=len(rows),
        successful=successful,
        failed=len(failures),
        failures=failures,
        created_ids=created_ids,
    )


@router.get("", response_model=List[Ticket])
def list_tickets(
    category: Optional[Category] = None,
    priority: Optional[Priority] = None,
    status_: Optional[Status] = Query(None, alias="status"),
    customer_id: Optional[str] = None,
    assigned_to: Optional[str] = None,
) -> List[Ticket]:
    return store.filter(
        category=category,
        priority=priority,
        status=status_,
        customer_id=customer_id,
        assigned_to=assigned_to,
    )


@router.get("/{ticket_id}", response_model=Ticket)
def get_ticket(ticket_id: UUID) -> Ticket:
    ticket = store.get(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.put("/{ticket_id}", response_model=Ticket)
def update_ticket(ticket_id: UUID, payload: TicketUpdate) -> Ticket:
    ticket = store.get(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(ticket, key, value)
    if ticket.status == Status.resolved and ticket.resolved_at is None:
        ticket.resolved_at = datetime.now(timezone.utc)
    store.update(ticket)
    return ticket


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(ticket_id: UUID):
    if not store.delete(ticket_id):
        raise HTTPException(status_code=404, detail="Ticket not found")
    return None


@router.post("/{ticket_id}/auto-classify", response_model=Ticket)
def auto_classify_ticket(ticket_id: UUID, override: bool = Query(False)) -> Ticket:
    ticket = store.get(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    cls = classify(ticket.subject, ticket.description, ticket_id=str(ticket.id))
    ticket.classification = cls
    if override or ticket.category is None:
        ticket.category = cls.category
    if override or ticket.priority is None:
        ticket.priority = cls.priority
    store.update(ticket)
    return ticket
