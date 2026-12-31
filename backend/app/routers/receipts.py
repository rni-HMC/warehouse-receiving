"""Receipt creation, review, and confirmation endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_db
from app.erply_client import erply
from app.models import ErplyStep, Receipt, ReceiptPhoto, Worker

router = APIRouter(prefix="/api/receipts", tags=["receipts"])


class PhotoInput(BaseModel):
    url: str


class ReceiptCreate(BaseModel):
    request_id: str
    worker_id: UUID
    photo_urls: list[str] = Field(min_length=1, max_length=4)


class ExtractedField(BaseModel):
    item_number: str | None = None
    barcode: str | None = None
    description: str | None = None
    pieces_per_pack: int | None = None
    packs_per_carton: int | None = None
    pieces_per_carton: int | None = None
    net_weight: dict | None = None
    gross_weight: dict | None = None
    dimensions: dict | None = None
    cartons_received: int | None = None
    bin_code: str | None = None
    uncertain_fields: list[str] = []


class MatchResult(BaseModel):
    decision: str
    product_id: int | None = None
    code: str | None = None
    name: str | None = None
    warnings: list[str] = []


class BinResult(BaseModel):
    bin_id: int | None = None
    code: str | None = None


class ReceiptPhotoOut(BaseModel):
    sort_order: int
    google_drive_url: str


class ReceiptOut(BaseModel):
    id: UUID
    request_id: str
    status: str
    worker_id: UUID
    photos: list[ReceiptPhotoOut]
    extracted: ExtractedField | None = None
    match: MatchResult | None = None
    bin: BinResult | None = None


class ReceiptConfirm(BaseModel):
    item_number: str | None = None
    barcode: str | None = None
    description: str | None = None
    pieces_per_pack: int | None = None
    packs_per_carton: int | None = None
    pieces_per_carton: int | None = None
    net_weight: float | None = None
    gross_weight: float | None = None
    length: float | None = None
    width: float | None = None
    height: float | None = None
    cartons_received: int | None = None
    total_quantity: int | None = None
    unit_name: str | None = "ea"
    bin_id: int | None = None
    bin_code: str | None = None
    sku_decision: str | None = None
    matched_product_id: int | None = None
    new_sku_code: str | None = None


class ErplyStepOut(BaseModel):
    step_order: int
    request_name: str
    status: str


class ReceiptConfirmedOut(ReceiptOut):
    message: str
    erply_steps: list[ErplyStepOut]


def _extract_from_photos(photo_urls: list[str]) -> ExtractedField:
    """Placeholder for Claude vision + structured output.

    Returns a realistic mock extraction for v1 development.
    """
    return ExtractedField(
        item_number="P273763",
        barcode=None,
        description="Boba Drinking Bear Plushies",
        pieces_per_pack=12,
        packs_per_carton=5,
        pieces_per_carton=60,
        net_weight={"value": 7.5, "unit": "lb"},
        gross_weight={"value": 8.6, "unit": "lb"},
        dimensions={"length": 20.5, "width": 16.0, "height": 14.0, "unit": "in"},
        cartons_received=5,
        bin_code="01-01-1",
        uncertain_fields=["gross_weight"],
    )


def _match_sku(extracted: ExtractedField) -> MatchResult:
    """Match extracted label data against Erply products."""
    item_number = (extracted.item_number or "").strip()
    barcode = (extracted.barcode or "").strip()

    candidates: list[dict] = []
    if item_number:
        candidates = erply.get_products(code=item_number)
    if not candidates and barcode:
        candidates = erply.get_products(code2=barcode)

    if not candidates:
        return MatchResult(decision="new", warnings=[])

    if len(candidates) == 1:
        product = candidates[0]
        return MatchResult(
            decision="existing",
            product_id=product.get("productID"),
            code=product.get("code"),
            name=product.get("name"),
            warnings=[],
        )

    # Multiple candidates: ask the worker to pick.
    return MatchResult(
        decision="ambiguous",
        warnings=[f"{len(candidates)} matching products found"],
    )


def _resolve_bin(extracted: ExtractedField) -> BinResult:
    """Resolve bin from extracted bin code via Erply WMS API."""
    bin_code = (extracted.bin_code or "").strip()
    if not bin_code:
        return BinResult()

    bins = erply.get_bins(code_prefix=bin_code)
    # Prefer exact match, otherwise first prefix match.
    exact = [b for b in bins if b.get("code", "").lower() == bin_code.lower()]
    chosen = exact[0] if exact else (bins[0] if bins else None)
    if chosen is None:
        return BinResult()

    return BinResult(bin_id=chosen.get("id"), code=chosen.get("code"))


@router.post("", response_model=ReceiptOut, status_code=status.HTTP_201_CREATED)
def create_receipt(payload: ReceiptCreate, db: Session = Depends(get_db)):
    """Create a receipt synchronously.

    Calls the label-reading service (currently mocked), matches the SKU, and
    returns a receipt ready for worker review.
    """
    existing = db.query(Receipt).filter(Receipt.request_id == payload.request_id).first()
    if existing:
        # Idempotent replay for double-taps / retries.
        return _receipt_to_out(existing)

    worker = db.query(Worker).filter(Worker.id == payload.worker_id, Worker.active == True).first()
    if worker is None:
        raise HTTPException(status_code=400, detail="Worker not found or inactive")

    receipt = Receipt(
        request_id=payload.request_id,
        worker_id=payload.worker_id,
        status="reading",
    )
    db.add(receipt)
    db.flush()  # to get receipt.id before adding photos

    for i, url in enumerate(payload.photo_urls):
        db.add(ReceiptPhoto(receipt_id=receipt.id, sort_order=i, google_drive_url=url))

    extracted = _extract_from_photos(payload.photo_urls)
    match = _match_sku(extracted)
    bin_result = _resolve_bin(extracted)

    receipt.status = "needs_review"
    receipt.extracted_json = extracted.model_dump(mode="json")
    receipt.sku_decision = match.decision
    receipt.matched_product_id = match.product_id
    receipt.bin_id = bin_result.bin_id
    receipt.bin_code = bin_result.code

    db.commit()
    db.refresh(receipt)
    return _receipt_to_out(receipt)


@router.get("/{receipt_id}", response_model=ReceiptOut)
def get_receipt(receipt_id: UUID, db: Session = Depends(get_db)):
    receipt = db.query(Receipt).filter(Receipt.id == receipt_id).first()
    if receipt is None:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return _receipt_to_out(receipt)


@router.post("/{receipt_id}/confirm", response_model=ReceiptConfirmedOut)
def confirm_receipt(receipt_id: UUID, payload: ReceiptConfirm, db: Session = Depends(get_db)):
    receipt = db.query(Receipt).filter(Receipt.id == receipt_id).first()
    if receipt is None:
        raise HTTPException(status_code=404, detail="Receipt not found")

    if receipt.status not in {"reading", "needs_review"}:
        raise HTTPException(status_code=400, detail=f"Receipt cannot be confirmed from status {receipt.status}")

    # Persist confirmed values.
    receipt.confirmed_json = payload.model_dump(mode="json")
    receipt.cartons_received = payload.cartons_received
    receipt.quantity_per_carton = payload.pieces_per_carton or payload.packs_per_carton
    receipt.total_quantity = payload.total_quantity
    receipt.unit_name = payload.unit_name or "ea"
    receipt.bin_id = payload.bin_id
    receipt.bin_code = payload.bin_code
    receipt.net_weight = payload.net_weight
    receipt.gross_weight = payload.gross_weight
    receipt.length = payload.length
    receipt.width = payload.width
    receipt.height = payload.height
    receipt.sku_decision = payload.sku_decision
    receipt.matched_product_id = payload.matched_product_id
    receipt.new_sku_code = payload.new_sku_code
    receipt.status = "confirmed"

    # Create placeholder Erply steps.
    steps = [
        ErplyStep(
            receipt_id=receipt.id,
            step_order=1,
            request_name="saveProduct",
            request_body={"dry_run": True, "note": "new SKU placeholder"},
            status="dry_run",
        ),
        ErplyStep(
            receipt_id=receipt.id,
            step_order=2,
            request_name="saveInventoryRegistration",
            request_body={"dry_run": True, "note": "stock addition placeholder"},
            status="dry_run",
        ),
        ErplyStep(
            receipt_id=receipt.id,
            step_order=3,
            request_name="binInventoryRecord",
            request_body={"dry_run": True, "note": "bin placement placeholder"},
            status="dry_run",
        ),
    ]
    for step in steps:
        db.add(step)

    db.commit()
    db.refresh(receipt)

    return ReceiptConfirmedOut(
        **_receipt_to_out(receipt).model_dump(),
        message="Saved. Not sent to Erply yet.",
        erply_steps=[
            ErplyStepOut(step_order=s.step_order, request_name=s.request_name, status=s.status)
            for s in steps
        ],
    )


def _receipt_to_out(receipt: Receipt) -> ReceiptOut:
    extracted = None
    if receipt.extracted_json:
        extracted = ExtractedField(**receipt.extracted_json)

    match = None
    if receipt.sku_decision:
        match = MatchResult(
            decision=receipt.sku_decision,
            product_id=receipt.matched_product_id,
            code=receipt.confirmed_json.get("item_number") if receipt.confirmed_json else None,
            name=None,
            warnings=[],
        )

    return ReceiptOut(
        id=receipt.id,
        request_id=receipt.request_id,
        status=receipt.status,
        worker_id=receipt.worker_id,
        photos=[
            ReceiptPhotoOut(sort_order=p.sort_order, google_drive_url=p.google_drive_url)
            for p in receipt.photos
        ],
        extracted=extracted,
        match=match,
        bin=BinResult(bin_id=receipt.bin_id, code=receipt.bin_code) if receipt.bin_id else None,
    )
