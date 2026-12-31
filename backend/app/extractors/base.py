"""Shared label extractor protocol and structured output model."""
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, Field


class ExtractedField(BaseModel):
    """Structured carton label data returned by any label extractor."""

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
    uncertain_fields: list[str] = Field(default_factory=list)


@runtime_checkable
class LabelExtractor(Protocol):
    """Pluggable label extractor interface.

    Implementations can be swapped by changing ``settings.label_extractor``.
    Future examples:
      - ``GPT4oMiniExtractor`` (cheap but less reliable)
      - ``TesseractExtractor`` (local OCR, no LLM cost)
      - ``MultiModelExtractor`` (ensemble combining OCR + LLM)
    """

    def extract(self, photo_urls: list[str]) -> ExtractedField:
        """Extract structured fields from one or more carton label photos.

        Args:
            photo_urls: Publicly accessible image URLs. The extractor may fetch
                them directly or pass them to a vision-capable model.

        Returns:
            An ``ExtractedField`` with as many populated fields as the source
            images permit. Missing/illegible fields must be ``None``.
        """
        ...
