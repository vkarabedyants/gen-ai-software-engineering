"""Routes for /accounts."""
from fastapi import APIRouter, HTTPException, Request

from ..balance import balance_for
from ..storage import store
from ..validators import is_valid_account

router = APIRouter(prefix="/accounts", tags=["accounts"])


def _validate_account_path(account_id: str) -> None:
    if not is_valid_account(account_id):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Validation failed",
                "details": [
                    {"field": "accountId", "message": "Account must match format ACC-XXXXX"},
                ],
            },
        )


@router.get("/{account_id}/balance")
def get_balance(account_id: str, request: Request):
    _validate_account_path(account_id)
    balances = balance_for(account_id, store.all())
    return {"accountId": account_id, "balances": balances}
