"""Label extractor factory.

The extractor is selected via the developer-side environment variable
``LABEL_EXTRACTOR``. This keeps the choice out of the admin UI while still
allowing future implementations to be dropped in and swapped.
"""
from app.config import settings
from app.extractors.base import ExtractedField, LabelExtractor
from app.extractors.claude_vision import ClaudeVisionExtractor
from app.extractors.mock import MockExtractor


__all__ = ["ExtractedField", "LabelExtractor", "get_extractor"]


def get_extractor() -> LabelExtractor:
    """Return the configured label extractor implementation."""
    name = (settings.label_extractor or "mock").lower()
    if name == "claude_vision":
        return ClaudeVisionExtractor(
            api_key=settings.openrouter_api_key,
            model=settings.openrouter_model,
            base_url=settings.openrouter_base_url,
        )
    if name == "mock":
        return MockExtractor()
    raise ValueError(f"Unknown label extractor: {name}")
