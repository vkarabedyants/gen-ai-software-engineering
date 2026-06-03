"""Task 5 — coarse performance benchmarks (5 tests).

These are sanity floors, not micro-benchmarks. They exist to catch obvious
regressions (e.g. O(n^2) blow-ups) on a developer laptop.
"""
import time

import pytest

from src.classifier import classify

from .conftest import make_ticket_payload


@pytest.mark.parametrize("n", [200])
def test_create_throughput(client, n):
    t0 = time.perf_counter()
    for i in range(n):
        r = client.post(
            "/tickets",
            json=make_ticket_payload(
                customer_id=f"cust-{i}", customer_email=f"u{i}@example.com",
            ),
        )
        assert r.status_code == 201
    elapsed = time.perf_counter() - t0
    # Should comfortably handle 200 creates in <10s on any modern laptop.
    assert elapsed < 10, f"create throughput too slow: {elapsed:.2f}s for {n}"


def test_list_after_many_creates(client):
    for i in range(200):
        client.post(
            "/tickets",
            json=make_ticket_payload(
                customer_id=f"cust-{i}", customer_email=f"u{i}@example.com",
            ),
        )
    t0 = time.perf_counter()
    r = client.get("/tickets")
    elapsed = time.perf_counter() - t0
    assert r.status_code == 200
    assert len(r.json()) == 200
    assert elapsed < 2, f"GET /tickets too slow: {elapsed:.2f}s"


def test_filter_is_indexed_or_acceptable(client):
    for i in range(200):
        client.post(
            "/tickets",
            json=make_ticket_payload(
                customer_id=f"cust-{i % 5}", customer_email=f"u{i}@example.com",
                priority="urgent" if i % 5 == 0 else "medium",
            ),
        )
    t0 = time.perf_counter()
    r = client.get("/tickets", params={"priority": "urgent"})
    elapsed = time.perf_counter() - t0
    assert len(r.json()) == 40
    assert elapsed < 1


def test_classify_throughput():
    text = "Production down — critical security issue, can't access dashboard, blocking."
    t0 = time.perf_counter()
    for _ in range(2000):
        classify("Subject", text)
    elapsed = time.perf_counter() - t0
    # Pure-Python regex, 2000 classifications should be well under 2s.
    assert elapsed < 2, f"classifier too slow: {elapsed:.2f}s"


def test_bulk_import_csv_under_budget(client, fixtures_dir):
    with open(fixtures_dir / "sample_tickets.csv", "rb") as f:
        t0 = time.perf_counter()
        r = client.post(
            "/tickets/import",
            files={"file": ("sample_tickets.csv", f, "text/csv")},
        )
        elapsed = time.perf_counter() - t0
    assert r.status_code == 200
    assert r.json()["successful"] == 50
    assert elapsed < 3, f"bulk import too slow: {elapsed:.2f}s"
