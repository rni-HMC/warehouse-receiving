"""Manual integration test for ClaudeVisionExtractor using the test image."""
import base64
import os
from pathlib import Path

# Inject repo path so we can import app modules.
repo = Path.home() / "projects" / "warehouse-receiving" / "backend"
import sys

sys.path.insert(0, str(repo))

from app.extractors.claude_vision import ClaudeVisionExtractor

KEY_PATH = Path("/tmp/openrouter-api-key")
IMAGE_PATH = Path.home() / "projects" / ".efforts" / "warehouse-receiving-workflow" / "testimage.jpg"

api_key = KEY_PATH.read_text().strip()
image_bytes = IMAGE_PATH.read_bytes()
encoded = base64.b64encode(image_bytes).decode()
data_uri = f"data:image/jpeg;base64,{encoded}"

print(f"Image: {IMAGE_PATH} ({len(image_bytes)} bytes)")
print("Calling OpenRouter Claude vision...")

extractor = ClaudeVisionExtractor(api_key=api_key)
result = extractor.extract([data_uri])

print("\nExtracted fields:")
print(result.model_dump_json(indent=2))
