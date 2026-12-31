"""Live Erply product search proxy."""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db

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


# In-memory mock products for v1. In production this calls Erply getProducts.
_MOCK_PRODUCTS = [
    {
        "product_id": 2499,
        "code": "P273763",
        "code2": "123456789012",
        "name": "Boba Drinking Bear Plushies - 12/pk 5bx/cs cs.60",
        "group_name": "Plush Toys",
        "unit_name": "ea",
        "net_weight": 7.5,
        "gross_weight": 8.6,
        "length": 20.5,
        "width": 16.0,
        "height": 14.0,
    },
    {
        "product_id": 3055,
        "code": "F287906",
        "code2": "737879104859",
        "name": "Lavender Plaid Floral Wrapping Paper - 20/pk 60bx/cs cs.60",
        "group_name": "Papers",
        "unit_name": "ea",
        "net_weight": 31.0,
        "gross_weight": 33.0,
        "length": 24.0,
        "width": 18.0,
        "height": 16.0,
    },
]


@router.get("", response_model=list[ProductOut])
def search_products(
    code: str | None = Query(None),
    barcode: str | None = Query(None),
    name: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """Look up Erply products by item number, barcode, or name fragment."""
    results = []
    for p in _MOCK_PRODUCTS:
        if code and code.lower() == p["code"].lower():
            results.append(p)
        elif barcode and p["code2"] and barcode.lower() == p["code2"].lower():
            results.append(p)
        elif name and name.lower() in p["name"].lower():
            results.append(p)
    return [ProductOut(**p) for p in results]
