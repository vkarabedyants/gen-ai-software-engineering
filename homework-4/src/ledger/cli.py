"""Tiny CLI entry point for the ledger.

Usage:
    python -m ledger.cli split <total> <n>
    python -m ledger.cli parse <amount>

Kept intentionally small; the pipeline operates on the library modules, the
CLI just makes the app runnable end-to-end.
"""
from __future__ import annotations

import sys
from typing import List

from .calculator import split_evenly
from .parser import format_cents, parse_amount


def main(argv: List[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__)
        return 0
    cmd, *rest = argv
    try:
        if cmd == "split":
            total = parse_amount(rest[0])
            n = int(rest[1])
            shares = split_evenly(total, n)
            print(", ".join(format_cents(s) for s in shares))
            print(f"sum={format_cents(sum(shares))} total={format_cents(total)}")
            return 0
        if cmd == "parse":
            print(format_cents(parse_amount(rest[0])))
            return 0
        print(f"unknown command: {cmd}", file=sys.stderr)
        return 2
    except (ValueError, IndexError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
