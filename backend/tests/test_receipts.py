"""Tests for warehouse receiving v1 endpoints."""
from uuid import uuid4

from app.models import Worker


def test_list_workers_empty(client):
    resp = client.get("/api/workers")
    assert resp.status_code == 200
    assert resp.json() == []


def test_create_and_list_worker(client, db):
    resp = client.post("/api/workers", json={"name": "Alice"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Alice"
    assert data["active"] is True

    resp = client.get("/api/workers")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_create_receipt_synchronous(client, db):
    worker = Worker(name="Bob")
    db.add(worker)
    db.commit()
    db.refresh(worker)

    resp = client.post(
        "/api/receipts",
        json={
            "request_id": "req-123",
            "worker_id": str(worker.id),
            "photo_urls": ["https://example.com/photo1.jpg"],
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "needs_review"
    assert data["worker_id"] == str(worker.id)
    assert len(data["photos"]) == 1
    assert data["extracted"]["item_number"] == "P273763"


def test_confirm_receipt(client, db):
    worker = Worker(name="Carol")
    db.add(worker)
    db.commit()
    db.refresh(worker)

    receipt = client.post(
        "/api/receipts",
        json={
            "request_id": "req-confirm",
            "worker_id": str(worker.id),
            "photo_urls": ["https://example.com/photo1.jpg"],
        },
    ).json()

    resp = client.post(
        f"/api/receipts/{receipt['id']}/confirm",
        json={
            "item_number": "P273763",
            "pieces_per_carton": 60,
            "net_weight": 7.5,
            "gross_weight": 8.6,
            "length": 20.5,
            "width": 16.0,
            "height": 14.0,
            "cartons_received": 5,
            "total_quantity": 300,
            "unit_name": "ea",
            "bin_id": 2,
            "bin_code": "01-01-1",
            "sku_decision": "existing",
            "matched_product_id": 2499,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "confirmed"
    assert data["message"] == "Saved. Not sent to Erply yet."
    assert len(data["erply_steps"]) == 3


def test_search_bins(client):
    resp = client.get("/api/bins?q=01")
    assert resp.status_code == 200
    codes = [b["code"] for b in resp.json()]
    assert "01-01-1" in codes
    assert "receiving_area" not in codes  # inactive


def test_search_products(client):
    resp = client.get("/api/products?code=P273763")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["code"] == "P273763"
