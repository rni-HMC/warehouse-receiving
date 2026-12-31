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

    def normalize_units(self) -> "ExtractedField":
        """Convert weight/dim units to project standard (lb / in).

        Mutates and returns self so callers can chain or call in place.
        """

        def to_lb(value: float | None, unit: str | None) -> tuple[float | None, str]:
            if value is None or unit is None:
                return value, unit or "lb"
            u = str(unit).lower().strip()
            if u in ("kg", "kgs", "kilogram", "kilograms"):
                return round(value * 2.20462, 2), "lb"
            if u in ("g", "gs", "gram", "grams"):
                return round(value * 0.00220462, 2), "lb"
            if u in ("oz", "ounce", "ounces"):
                return round(value * 0.0625, 2), "lb"
            return value, "lb"

        def to_in(value: float | None, unit: str | None) -> float | None:
            if value is None or unit is None:
                return value
            u = str(unit).lower().strip()
            if u in ("cm", "cms", "centimeter", "centimeters"):
                return round(value * 0.393701, 2)
            if u in ("mm", "mms", "millimeter", "millimeters"):
                return round(value * 0.0393701, 2)
            if u in ("m", "meter", "meters", "metre", "metres"):
                return round(value * 39.3701, 2)
            return value

        if self.net_weight:
            v, u = to_lb(self.net_weight.get("value"), self.net_weight.get("unit"))
            self.net_weight = {"value": v, "unit": u}
        if self.gross_weight:
            v, u = to_lb(self.gross_weight.get("value"), self.gross_weight.get("unit"))
            self.gross_weight = {"value": v, "unit": u}
        if self.dimensions:
            self.dimensions = {
                "length": to_in(self.dimensions.get("length"), self.dimensions.get("unit")),
                "width": to_in(self.dimensions.get("width"), self.dimensions.get("unit")),
                "height": to_in(self.dimensions.get("height"), self.dimensions.get("unit")),
                "unit": "in",
            }
        return self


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
