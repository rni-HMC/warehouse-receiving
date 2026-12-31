"""Bin search proxy: prefers local snapshot, falls back to live Erply WMS."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.erply_client import erply
from app.models import BinSnapshot

router = APIRouter(prefix="/api/bins", tags=["bins"])


class BinOut(BaseModel):
    bin_id: int
    warehouse_id: int
    code: str
    active: bool
    preferred: bool


def _snapshot_to_out(b: BinSnapshot) -> BinOut:
    return BinOut(
        bin_id=b.erply_bin_id,
        warehouse_id=b.warehouse_id,
        code=b.code,
        active=b.active,
        preferred=b.preferred,
    )


def _erply_to_out(b: dict) -> BinOut:
    return BinOut(
        bin_id=b.get("id", 0),
        warehouse_id=b.get("warehouseId", 0),
        code=b.get("code", ""),
        active=bool(b.get("active")),
        preferred=bool(b.get("preferred")),
    )


@router.get("", response_model=list[BinOut])
def search_bins(q: str = Query("", description="Bin code prefix"), db: Session = Depends(get_db)):
    """Search active bins. Prefers local snapshot; falls back to live Erply."""
    snapshot_results = (
        db.query(BinSnapshot)
        .filter(BinSnapshot.active == True)
        .filter(BinSnapshot.code.ilike(f"%{q}%"))
        .limit(50)
        .all()
    )

    if snapshot_results:
        return [_snapshot_to_out(b) for b in snapshot_results]

    # Fallback to live Erply.
    try:
        bins = erply.get_bins(code_prefix=q)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Erply bin lookup failed: {exc}")

    return [_erply_to_out(b) for b in bins]
