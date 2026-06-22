#!/usr/bin/env python3
"""PreToolUse coverage-gate hook for Claude Code (Homework 6, Task 3).

Wired into ``.claude/settings.json`` as a ``PreToolUse`` hook on the ``Bash``
tool. On every Bash call it reads the hook payload from **stdin**, inspects
``tool_input.command``, and:

* if the command is **not** a ``git push`` → exits 0 (allow, no-op);
* if it **is** a ``git push`` → runs the test suite with coverage and, when total
  coverage is **below the threshold (default 80%)**, **blocks the push** by
  printing the reason to stderr and exiting with code **2** (Claude Code treats a
  PreToolUse exit code 2 as "block this tool call"). A newer-style JSON decision
  is also emitted on stdout for clients that parse it.

The threshold is overridable with ``COVERAGE_GATE_MIN`` (used to demonstrate the
block path in tests/screenshots without breaking a real run).

Written in Python (not bash+jq) so it runs identically on Windows and POSIX.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

# homework-6/  (this file is homework-6/.claude/hooks/coverage_gate.py)
PROJECT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_MIN = 80
TOTAL_RE = re.compile(r"^TOTAL\s+\d+\s+\d+\s+(\d+)%", re.MULTILINE)


def _read_command() -> str:
    """Extract tool_input.command from the hook's stdin JSON (tolerant of junk)."""
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return ""
    return (payload.get("tool_input") or {}).get("command", "") or ""


def _is_git_push(command: str) -> bool:
    """True if any sub-command in the bash string is a ``git push``."""
    for part in re.split(r"&&|\|\||;", command):
        if re.match(r"\s*git\s+push\b", part):
            return True
    return False


def _measure_coverage() -> tuple[int | None, str]:
    """Run pytest+coverage in the project and return (total_percent, raw_output)."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--cov=.", "--cov-report=term-missing", "-q"],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
    )
    output = proc.stdout + proc.stderr
    match = TOTAL_RE.search(output)
    return (int(match.group(1)) if match else None), output


def _block(reason: str) -> None:
    """Emit a block decision (both mechanisms) and exit non-zero."""
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
        )
    )
    print(f"[coverage-gate] BLOCKED: {reason}", file=sys.stderr)
    sys.exit(2)


def main() -> int:
    command = _read_command()
    if not _is_git_push(command):
        return 0  # not a push — nothing to gate

    threshold = int(os.environ.get("COVERAGE_GATE_MIN", DEFAULT_MIN))
    percent, output = _measure_coverage()

    if percent is None:
        _block("could not determine coverage (test run failed). See output:\n" + output[-500:])
    elif percent < threshold:
        _block(f"coverage {percent}% is below the required {threshold}%. Fix tests before pushing.")

    print(f"[coverage-gate] OK: coverage {percent}% >= {threshold}% - push allowed.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
