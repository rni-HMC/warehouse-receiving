"""SQLAlchemy models for warehouse receiving v1."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class PingLog(Base):
    """Original scaffold dummy model. Kept for backwards compatibility."""

    __tablename__ = "ping_log"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WebhookEvent(Base):
    """Original scaffold webhook receiver model. Kept for backwards compatibility."""

    __tablename__ = "webhook_event"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source: Mapped[str] = mapped_column(index=True)
    payload: Mapped[dict] = mapped_column(JSONB)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Worker(Base):
    """Warehouse worker who can receive items."""

    __tablename__ = "worker"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    receipts: Mapped[list["Receipt"]] = relationship(back_populates="worker")


class Receipt(Base):
    """Central receipt record. Saved before any Erply write."""

    __tablename__ = "receipt"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    worker_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("worker.id"), nullable=False)

    status: Mapped[str] = mapped_column(
        String(32), default="reading", nullable=False
    )  # reading | needs_review | confirmed | sent | read_failed | send_failed | cancelled

    extracted_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    confirmed_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    sku_decision: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )  # existing | new | ambiguous | admin_review
    matched_product_id: Mapped[int | None] = mapped_column(nullable=True)
    new_sku_code: Mapped[str | None] = mapped_column(String(255), nullable=True)

    cartons_received: Mapped[int | None] = mapped_column(nullable=True)
    quantity_per_carton: Mapped[int | None] = mapped_column(nullable=True)
    total_quantity: Mapped[int | None] = mapped_column(nullable=True)
    unit_name: Mapped[str | None] = mapped_column(String(32), nullable=True)  # ea | pk

    bin_id: Mapped[int | None] = mapped_column(nullable=True)
    bin_code: Mapped[str | None] = mapped_column(String(255), nullable=True)

    net_weight: Mapped[float | None] = mapped_column(nullable=True)
    gross_weight: Mapped[float | None] = mapped_column(nullable=True)
    length: Mapped[float | None] = mapped_column(nullable=True)
    width: Mapped[float | None] = mapped_column(nullable=True)
    height: Mapped[float | None] = mapped_column(nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    worker: Mapped["Worker"] = relationship(back_populates="receipts")
    photos: Mapped[list["ReceiptPhoto"]] = relationship(
        back_populates="receipt", cascade="all, delete-orphan"
    )
    erply_steps: Mapped[list["ErplyStep"]] = relationship(
        back_populates="receipt", cascade="all, delete-orphan"
    )


class ReceiptPhoto(Base):
    """Photo for a receipt.

    v1 stores either a public URL (e.g. future S3/ImgBB) or a base64 data URI
    captured directly from the phone. The column is TEXT to accommodate data URIs.
    """

    __tablename__ = "receipt_photo"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    receipt_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("receipt.id"), nullable=False)
    sort_order: Mapped[int] = mapped_column(default=0, nullable=False)
    google_drive_url: Mapped[str] = mapped_column(Text, nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    receipt: Mapped["Receipt"] = relationship(back_populates="photos")


class ErplyStep(Base):
    """Placeholder log of an Erply write that would be performed."""

    __tablename__ = "erply_step"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    receipt_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("receipt.id"), nullable=False)
    step_order: Mapped[int] = mapped_column(nullable=False)
    request_name: Mapped[str] = mapped_column(
        String(64), nullable=False
    )  # saveProduct | saveInventoryRegistration | binInventoryRecord
    request_body: Mapped[dict] = mapped_column(JSONB, default=dict)
    response_body: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default="pending", nullable=False
    )  # pending | dry_run | success | failed
    attempts: Mapped[int] = mapped_column(default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    receipt: Mapped["Receipt"] = relationship(back_populates="erply_steps")


class ProductSnapshot(Base):
    """Local cache of Erply products for fast matching."""

    __tablename__ = "product_snapshot"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    erply_product_id: Mapped[int] = mapped_column(unique=True, nullable=False, index=True)
    code: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    code2: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    name: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    group_id: Mapped[int | None] = mapped_column(nullable=True)
    group_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    unit_id: Mapped[int | None] = mapped_column(nullable=True)
    unit_name: Mapped[str | None] = mapped_column(String(32), nullable=True)
    net_weight: Mapped[float | None] = mapped_column(nullable=True)
    gross_weight: Mapped[float | None] = mapped_column(nullable=True)
    length: Mapped[float | None] = mapped_column(nullable=True)
    width: Mapped[float | None] = mapped_column(nullable=True)
    height: Mapped[float | None] = mapped_column(nullable=True)
    raw_json: Mapped[dict] = mapped_column(JSONB, default=dict)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BinSnapshot(Base):
    """Local cache of Erply WMS bins for fast autocomplete."""

    __tablename__ = "bin_snapshot"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    erply_bin_id: Mapped[int] = mapped_column(unique=True, nullable=False, index=True)
    warehouse_id: Mapped[int] = mapped_column(nullable=False)
    code: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    active: Mapped[bool] = mapped_column(default=True)
    preferred: Mapped[bool] = mapped_column(default=False)
    allowed_product: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
