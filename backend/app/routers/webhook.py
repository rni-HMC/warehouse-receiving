from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import generated_models
from app.db import get_db
from app.models import WebhookEvent

router = APIRouter(prefix="/v1/webhooks", tags=["webhooks"])


@router.post(
    "/{source}",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=generated_models.WebhookReceipt,
    operation_id="receiveWebhook",
)
def receive_webhook(source: str, payload: dict, db: Session = Depends(get_db)):
    """Receive an incoming webhook from `source`, persist it, and return a receipt."""
    event = WebhookEvent(source=source, payload=payload)
    db.add(event)
    db.commit()
    db.refresh(event)
    return generated_models.WebhookReceipt(
        id=event.id,
        source=event.source,
        received=True,
    )
