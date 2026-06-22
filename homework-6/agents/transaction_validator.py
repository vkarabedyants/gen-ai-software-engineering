"""Agent 1 of the pipeline: **Transaction Validator**.

Checks each raw transaction for structural and business validity *before* any
risk or settlement work happens:

* all required fields present and non-empty,
* the ``amount`` string is well-formed (parsed with :func:`common.money.parse_money`),
* the amount sign makes sense for the ``transaction_type`` (a normal transfer
  must be positive; a ``refund`` may be negative; zero is never allowed),
* the ``currency`` is a real ISO 4217 code.

Pure decision logic lives in :func:`validate_transaction` so it is trivially
unit-testable. The module is also runnable as a CLI in ``--dry-run`` mode (used
by the ``/validate-transactions`` skill) to report validity without processing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Support both "python -m agents.transaction_validator" and direct execution.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.money import MoneyError, is_valid_currency, parse_money  # noqa: E402

AGENT_NAME = "transaction_validator"

REQUIRED_FIELDS = (
    "transaction_id",
    "timestamp",
    "source_account",
    "destination_account",
    "amount",
    "currency",
    "transaction_type",
)


def validate_transaction(txn: dict) -> dict:
    """Validate one raw transaction.

    Returns ``{"valid": bool, "reasons": [...], "status": "validated"|"rejected"}``.
    ``reasons`` is empty when valid and lists every failure otherwise.

    >>> validate_transaction({
    ...   "transaction_id": "T", "timestamp": "2026-03-16T09:00:00Z",
    ...   "source_account": "A", "destination_account": "B",
    ...   "amount": "1500.00", "currency": "USD", "transaction_type": "transfer",
    ... })["status"]
    'validated'
    >>> validate_transaction({"transaction_id": "T", "amount": "10.00",
    ...   "currency": "XYZ", "transaction_type": "transfer",
    ...   "timestamp": "t", "source_account": "A",
    ...   "destination_account": "B"})["reasons"]
    ['unknown currency: XYZ']
    """
    reasons: list[str] = []

    for field in REQUIRED_FIELDS:
        if not txn.get(field):
            reasons.append(f"missing field: {field}")

    # Only attempt amount/currency checks when those fields exist.
    if txn.get("amount"):
        try:
            amount = parse_money(txn["amount"])
        except MoneyError as exc:
            reasons.append(f"invalid amount: {exc}")
        else:
            txn_type = txn.get("transaction_type")
            if amount == 0:
                reasons.append("zero amount not allowed")
            elif amount < 0 and txn_type != "refund":
                reasons.append("negative amount only allowed for refunds")

    if txn.get("currency") and not is_valid_currency(txn["currency"]):
        reasons.append(f"unknown currency: {txn['currency']}")

    valid = not reasons
    return {
        "valid": valid,
        "reasons": reasons,
        "status": "validated" if valid else "rejected",
    }


def process(data: dict) -> dict:
    """Apply validation to a message ``data`` payload and annotate it in place.

    Adds ``status`` and (when rejected) ``rejection_reason``.
    """
    result = validate_transaction(data)
    data["status"] = result["status"]
    if not result["valid"]:
        data["rejection_reason"] = "; ".join(result["reasons"])
    return data


def _dry_run(sample_path: Path) -> int:
    """Print a validity table for every transaction in ``sample_path``."""
    transactions = json.loads(sample_path.read_text(encoding="utf-8"))
    valid = invalid = 0
    print(f"{'TXN':<8} {'RESULT':<10} REASONS")
    print("-" * 60)
    for txn in transactions:
        result = validate_transaction(txn)
        if result["valid"]:
            valid += 1
        else:
            invalid += 1
        reasons = "; ".join(result["reasons"]) or "-"
        print(f"{txn.get('transaction_id', '?'):<8} {result['status']:<10} {reasons}")
    print("-" * 60)
    print(f"total={valid + invalid}  valid={valid}  invalid={invalid}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Transaction validator")
    parser.add_argument("--dry-run", action="store_true", help="report validity only")
    parser.add_argument(
        "--sample",
        default=str(Path(__file__).resolve().parent.parent / "sample-transactions.json"),
        help="path to sample-transactions.json",
    )
    args = parser.parse_args(argv)
    if args.dry_run:
        return _dry_run(Path(args.sample))
    parser.error("nothing to do: pass --dry-run (the pipeline runs via integrator.py)")
    return 2  # pragma: no cover


if __name__ == "__main__":  # pragma: no cover - CLI entrypoint
    raise SystemExit(main())
