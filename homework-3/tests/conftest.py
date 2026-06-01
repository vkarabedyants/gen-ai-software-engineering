"""Fixtures for the HW3 specification-validation suite.

HW3 ships no feature code (spec-only homework). These tests instead validate
the *specification package itself*: structural completeness, traceability
(goal -> objective -> task -> acceptance), and rubric coverage. They parse the
markdown deliverables and assert invariants a human reviewer would otherwise
check by hand.
"""
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]

FILES = {
    "spec": ROOT / "specification.md",
    "agents": ROOT / "agents.md",
    "readme": ROOT / "README.md",
    "copilot": ROOT / ".github" / "copilot-instructions.md",
    "claude": ROOT / ".claude" / "rules.md",
}


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def files() -> dict[str, Path]:
    return FILES


@pytest.fixture(scope="session")
def spec_text() -> str:
    return FILES["spec"].read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def agents_text() -> str:
    return FILES["agents"].read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def readme_text() -> str:
    return FILES["readme"].read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def copilot_text() -> str:
    return FILES["copilot"].read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def claude_text() -> str:
    return FILES["claude"].read_text(encoding="utf-8")


# ---- shared parsing helpers ----

def task_blocks(spec: str) -> dict[str, str]:
    """Split spec §8 into {task_id: block_text} for T1.. headers."""
    blocks: dict[str, str] = {}
    pattern = re.compile(r"^### (T\d+)\b.*$", re.MULTILINE)
    matches = list(pattern.finditer(spec))
    for i, m in enumerate(matches):
        tid = m.group(1)
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(spec)
        blocks[tid] = spec[start:end]
    return blocks


@pytest.fixture(scope="session")
def tasks(spec_text) -> dict[str, str]:
    return task_blocks(spec_text)
