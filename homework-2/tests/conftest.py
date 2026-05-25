"""Shared pytest fixtures."""
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.main import create_app  # noqa: E402
from src.storage import store  # noqa: E402

FIXTURES = ROOT / "fixtures"


@pytest.fixture
def app():
    store.reset()
    return create_app()


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


from .factories import ticket_payload as _ticket_payload  # noqa: E402


def make_ticket_payload(**overrides):
    """Back-compat shim; new tests should import from tests.factories."""
    return _ticket_payload(**overrides)
