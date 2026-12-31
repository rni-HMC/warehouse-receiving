"""Admin endpoints: PIN gate, unsent receipts, worker management helpers."""
from uuid import UUID

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import Receipt
from app.sync_service import sync_bins, sync_products

router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin_pin(x_admin_pin: Annotated[str | None, Header()] = None):
    if not settings.admin_pin:
        return True
    if x_admin_pin != settings.admin_pin:
        raise HTTPException(status_code=401, detail="Invalid admin PIN")
    return True


class PinIn(BaseModel):
    pin: str


class PinOut(BaseModel):
    valid: bool


class SyncOut(BaseModel):
    imported: int


class UnsentReceiptOut(BaseModel):
    id: UUID
    request_id: str
    status: str
    worker_id: UUID
    created_at: str
    sku_decision: str | None = None
    matched_product_id: int | None = None
    bin_code: str | None = None


@router.post("/verify-pin", response_model=PinOut)
def verify_pin(payload: PinIn):
    """Validate the shared admin PIN.

    If ADMIN_PIN is not configured, any non-empty PIN is accepted for v1.
    """
    if not settings.admin_pin:
        return PinOut(valid=len(payload.pin) > 0)
    return PinOut(valid=payload.pin == settings.admin_pin)


@router.post("/sync-products", response_model=SyncOut)
def sync_products_endpoint(
    _=Depends(require_admin_pin),
    db: Session = Depends(get_db),
):
    """Pull all active Erply products into the local snapshot."""
    result = sync_products(db)
    return SyncOut(**result)


@router.post("/sync-bins", response_model=SyncOut)
def sync_bins_endpoint(
    _=Depends(require_admin_pin),
    db: Session = Depends(get_db),
):
    """Pull all active Erply bins into the local snapshot."""
    result = sync_bins(db)
    return SyncOut(**result)


@router.get("/unsent-receipts", response_model=list[UnsentReceiptOut])
def list_unsent_receipts(
    _=Depends(require_admin_pin),
    db: Session = Depends(get_db),
):
    """Return receipts that are confirmed but not yet sent to Erply."""
    receipts = (
        db.query(Receipt)
        .filter(Receipt.status.in_(["confirmed", "send_failed"]))
        .order_by(Receipt.created_at.desc())
        .all()
    )
    return [
        UnsentReceiptOut(
            id=r.id,
            request_id=r.request_id,
            status=r.status,
            worker_id=r.worker_id,
            created_at=r.created_at.isoformat() if r.created_at else "",
            sku_decision=r.sku_decision,
            matched_product_id=r.matched_product_id,
            bin_code=r.bin_code,
        )
        for r in receipts
    ]
