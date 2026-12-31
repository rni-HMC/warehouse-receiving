"""Tests for the swappable label extractor interface."""
from app.config import settings
from app.extractors import ExtractedField, get_extractor
from app.extractors.claude_vision import ClaudeVisionExtractor
from app.extractors.mock import MockExtractor


def test_factory_returns_mock_by_default(monkeypatch):
    monkeypatch.setattr(settings, "label_extractor", "mock")
    extractor = get_extractor()
    assert isinstance(extractor, MockExtractor)


def test_factory_returns_claude_vision_when_configured(monkeypatch):
    monkeypatch.setattr(settings, "label_extractor", "claude_vision")
    monkeypatch.setattr(settings, "openrouter_api_key", "sk-test")
    extractor = get_extractor()
    assert isinstance(extractor, ClaudeVisionExtractor)


def test_mock_extractor_returns_expected_shape():
    result = MockExtractor().extract(["http://example.com/label.jpg"])
    assert isinstance(result, ExtractedField)
    assert result.item_number == "P273763"
    assert result.cartons_received == 5


def test_claude_vision_extractor_requires_api_key():
    try:
        ClaudeVisionExtractor(api_key=None)
    except ValueError as exc:
        assert "OPENROUTER_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected ValueError for missing API key")
