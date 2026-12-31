"""Product search proxy: prefers local snapshot, falls back to live Erply."""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db import get_db
from app.erply_client import erply
from app.models import ProductSnapshot

router = APIRouter(prefix="/api/products", tags=["products"])


class ProductOut(BaseModel):
    product_id: int
    code: str
    code2: str | None = None
    name: str
    group_name: str | None = None
    unit_name: str | None = None
    net_weight: float | None = None
    gross_weight: float | None = None
    length: float | None = None
    width: float | None = None
    height: float | None = None


def _snapshot_to_out(p: ProductSnapshot) -> ProductOut:
    return ProductOut(
        product_id=p.erply_product_id,
        code=p.code or "",
        code2=p.code2,
        name=p.name or "",
        group_name=p.group_name,
        unit_name=p.unit_name,
        net_weight=p.net_weight,
        gross_weight=p.gross_weight,
        length=p.length,
        width=p.width,
        height=p.height,
    )


def _erply_to_out(p: dict[str, Any]) -> ProductOut:
    def to_float(value: Any) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    return ProductOut(
        product_id=p.get("productID", 0),
        code=p.get("code", ""),
        code2=p.get("code2") or None,
        name=p.get("name", ""),
        group_name=p.get("groupName") or None,
        unit_name=None,
        net_weight=to_float(p.get("netWeight")),
        gross_weight=to_float(p.get("grossWeight")),
        length=to_float(p.get("length")),
        width=to_float(p.get("width")),
        height=to_float(p.get("height")),
    )


@router.get("", response_model=list[ProductOut])
def search_products(
    code: str | None = Query(None),
    barcode: str | None = Query(None),
    name: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """Look up products. Prefers the local snapshot; falls back to live Erply."""
    if not code and not barcode and not name:
        raise HTTPException(status_code=400, detail="Provide code, barcode, or name")

    # Try local snapshot first.
    query = db.query(ProductSnapshot)
    filters = []
    if code:
        filters.append(ProductSnapshot.code.ilike(code))
    if barcode:
        filters.append(ProductSnapshot.code2.ilike(barcode))
    if name:
        filters.append(ProductSnapshot.name.ilike(f"%{name}%"))
    if filters:
        query = query.filter(or_(*filters))
    snapshot_results = query.limit(50).all()

    if snapshot_results:
        return [_snapshot_to_out(p) for p in snapshot_results]

    # Fallback to live Erply.
    try:
        products = erply.get_products(code=code, code2=barcode, name=name)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Erply product lookup failed: {exc}")

    return [_erply_to_out(p) for p in products]
