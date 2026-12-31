"""Mock extractor that returns consistent demo data for tests and local dev."""
from app.extractors.base import ExtractedField


class MockExtractor:
    """Return the same canned extraction every time.

    Useful for unit tests, local backend iteration, and early UI demos where
    you don't want to burn API credits.
    """

    def extract(self, photo_urls: list[str]) -> ExtractedField:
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
