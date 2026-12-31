"""Live Erply WMS bin search proxy."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db

router = APIRouter(prefix="/api/bins", tags=["bins"])


class BinOut(BaseModel):
    bin_id: int
    warehouse_id: int
    code: str
    active: bool
    preferred: bool


# In-memory mock bins for v1. In production this calls Erply WMS GET /v1/bin.
_MOCK_BINS = [
    {"bin_id": 1, "warehouse_id": 1, "code": "receiving_area", "active": False, "preferred": True},
    {"bin_id": 2, "warehouse_id": 1, "code": "01-01-1", "active": True, "preferred": False},
    {"bin_id": 3, "warehouse_id": 1, "code": "01-01-2", "active": True, "preferred": False},
    {"bin_id": 4, "warehouse_id": 1, "code": "01-02-1", "active": True, "preferred": False},
    {"bin_id": 5, "warehouse_id": 1, "code": "01-02-2", "active": True, "preferred": False},
]


@router.get("", response_model=list[BinOut])
def search_bins(q: str = Query("", description="Bin code prefix"), db: Session = Depends(get_db)):
    """Search active Erply bins by code prefix."""
    q = q.lower()
    results = [b for b in _MOCK_BINS if b["active"] and q in b["code"].lower()]
    return [BinOut(**b) for b in results]
