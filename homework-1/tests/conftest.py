"""Shared pytest fixtures."""
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

# Make `src` importable when pytest is run from the homework-1 directory.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.main import create_app  # noqa: E402
from src.storage import store  # noqa: E402


@pytest.fixture
def app():
    """Fresh FastAPI app with rate limiting effectively disabled for unit tests."""
    store.reset()
    return create_app(default_limits=["100000/minute"])


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def limited_app():
    """App with a tiny rate limit so we can exercise the 429 path quickly."""
    store.reset()
    return create_app(default_limits=["3/minute"])


@pytest.fixture
def limited_client(limited_app):
    with TestClient(limited_app) as c:
        yield c
