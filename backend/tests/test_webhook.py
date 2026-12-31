"""Tests for the incoming webhook receiver."""
from app.models import WebhookEvent


def test_receive_webhook(client, db):
    payload = {"type": "invoice.paid", "id": "evt_123"}
    response = client.post("/v1/webhooks/stripe", json=payload)
    assert response.status_code == 202
    data = response.json()
    assert data["source"] == "stripe"
    assert data["received"] is True
    assert "id" in data

    # The endpoint commits to the DB; with SAVEPOINT isolation the row is visible
    # inside the same outer transaction.
    event = db.get(WebhookEvent, data["id"])
    assert event is not None
    assert event.source == "stripe"
    assert event.payload == payload
    assert event.processed_at is None
