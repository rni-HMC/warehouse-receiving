"""Sync products and bins from Erply into local snapshots."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.db import get_db
from app.erply_client import erply
from app.models import BinSnapshot, ProductSnapshot


def _to_float(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def sync_products(db: Session) -> dict:
    """Pull all active Erply products into product_snapshot."""
    unit_map = erply.get_product_units()
    all_products: list[dict] = []
    page = 1
    while True:
        data = erply.get_products(records_on_page=1000, page_no=page)
        if not data:
            break
        all_products.extend(data)
        if len(data) < 1000:
            break
        page += 1

    # Wipe and rebuild for simplicity.
    db.query(ProductSnapshot).delete()
    now = datetime.utcnow()
    for p in all_products:
        if p.get("active") == 0:
            continue
        snapshot = ProductSnapshot(
            erply_product_id=p.get("productID", 0),
            code=p.get("code") or None,
            code2=p.get("code2") or None,
            name=p.get("name") or None,
            group_id=p.get("groupID") or None,
            group_name=p.get("groupName") or None,
            unit_id=p.get("unitID") or None,
            unit_name=unit_map.get(p.get("unitID", 0)),
            net_weight=_to_float(p.get("netWeight")),
            gross_weight=_to_float(p.get("grossWeight")),
            length=_to_float(p.get("length")),
            width=_to_float(p.get("width")),
            height=_to_float(p.get("height")),
            raw_json=p,
            fetched_at=now,
        )
        db.add(snapshot)
    db.commit()
    return {"imported": len(all_products)}


def sync_bins(db: Session) -> dict:
    """Pull all active Erply bins into bin_snapshot."""
    bins = erply.get_bins(page_size=1000)

    db.query(BinSnapshot).delete()
    now = datetime.utcnow()
    for b in bins:
        snapshot = BinSnapshot(
            erply_bin_id=b.get("id", 0),
            warehouse_id=b.get("warehouseId", 0),
            code=b.get("code", ""),
            active=bool(b.get("active")),
            preferred=bool(b.get("preferred")),
            allowed_product=b.get("allowedProduct") or None,
            fetched_at=now,
        )
        db.add(snapshot)
    db.commit()
    return {"imported": len(bins)}
