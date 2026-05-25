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


def make_ticket_payload(**overrides):
    payload = {
        "customer_id": "cust-001",
        "customer_email": "alice@example.com",
        "customer_name": "Alice",
        "subject": "Login broken after password reset",
        "description": "I cannot access my account since this morning, please help asap.",
    }
    payload.update(overrides)
    return payload
