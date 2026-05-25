"""Routes for /transactions."""
import csv
import io
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from ..models import Transaction, TransactionCreate, TransactionType
from ..storage import store
from ..validators import is_valid_account

router = APIRouter(prefix="/transactions", tags=["transactions"])


def _ensure_type_accounts(payload: TransactionCreate) -> None:
    """Cross-field rules tied to transaction type."""
    if payload.type == TransactionType.transfer:
        if not payload.fromAccount or not payload.toAccount:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Validation failed",
                    "details": [
                        {"field": "fromAccount/toAccount",
                         "message": "Transfer requires both fromAccount and toAccount"},
                    ],
                },
            )
        if payload.fromAccount == payload.toAccount:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Validation failed",
                    "details": [
                        {"field": "toAccount",
                         "message": "Transfer requires distinct accounts"},
                    ],
                },
            )
    elif payload.type == TransactionType.deposit:
        if not payload.toAccount:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Validation failed",
                    "details": [
                        {"field": "toAccount", "message": "Deposit requires toAccount"},
                    ],
                },
            )
    elif payload.type == TransactionType.withdrawal:
        if not payload.fromAccount:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Validation failed",
                    "details": [
                        {"field": "fromAccount", "message": "Withdrawal requires fromAccount"},
                    ],
                },
            )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=Transaction)
def create_transaction(payload: TransactionCreate, request: Request) -> Transaction:
    _ensure_type_accounts(payload)
    tx = Transaction(
        fromAccount=payload.fromAccount,
        toAccount=payload.toAccount,
        amount=payload.amount,
        currency=payload.currency,
        type=payload.type,
    )
    store.add(tx)
    return tx


@router.get("/export")
def export_transactions(request: Request, format: str = Query("csv")):
    """Export transactions. Currently only CSV is supported."""
    if format.lower() != "csv":
        raise HTTPException(status_code=400, detail="Only format=csv is supported")

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["id", "fromAccount", "toAccount", "amount", "currency", "type", "timestamp", "status"]
    )
    for tx in store.all():
        writer.writerow([
            tx.id,
            tx.fromAccount or "",
            tx.toAccount or "",
            f"{tx.amount:.2f}",
            tx.currency,
            tx.type.value,
            tx.timestamp.isoformat(),
            tx.status.value,
        ])
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="transactions.csv"'},
    )


@router.get("", response_model=list[Transaction])
def list_transactions(
    request: Request,
    accountId: Optional[str] = Query(None),
    type: Optional[TransactionType] = Query(None),
    from_: Optional[datetime] = Query(None, alias="from"),
    to: Optional[datetime] = Query(None),
) -> list[Transaction]:
    if accountId is not None and not is_valid_account(accountId):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Validation failed",
                "details": [
                    {"field": "accountId", "message": "Account must match format ACC-XXXXX"},
                ],
            },
        )
    return store.filter(account_id=accountId, type_=type, date_from=from_, date_to=to)


@router.get("/{tx_id}", response_model=Transaction)
def get_transaction(tx_id: str, request: Request) -> Transaction:
    tx = store.get(tx_id)
    if tx is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return tx
