"""Claude 3.5 Sonnet vision extractor via OpenRouter."""
import json
from typing import Any

import httpx

from app.extractors.base import ExtractedField


_DEFAULT_SYSTEM_PROMPT = """You are a warehouse receiving clerk reading carton labels from photos.
Read every number you can see on the carton and return exactly one JSON object with these keys and no markdown:

- item_number (string or null): supplier / model number, style code, or item #
- barcode (string or null): UPC, EAN, or GTIN
- description (string or null): product description
- pieces_per_pack (int or null)
- packs_per_carton (int or null)
- pieces_per_carton (int or null): total pieces inside one carton
- net_weight (object or null): {"value": number, "unit": string}
- gross_weight (object or null): {"value": number, "unit": string}
- dimensions (object or null): {"length": number, "width": number, "height": number, "unit": string}
- cartons_received (int or null): number of cartons of this SKU in the shipment
- bin_code (string or null): destination bin code if visible
- uncertain_fields (list of strings): names of any fields you are unsure about

Weights and dimensions are important — report them even if they are small print.
Use "lb" and "in" as defaults if units are not explicitly labeled; otherwise report the unit exactly as shown (kg, g, cm, mm, m, etc.).
If a field is not visible, set it to null.
Output ONLY valid JSON."""


class ClaudeVisionExtractor:
    """Call a vision-capable Claude model through OpenRouter.

    This is the v1 default extractor. It can be swapped later for a cheaper
    OCR/text-only extractor by creating a new class that implements
    ``LabelExtractor`` and pointing ``settings.label_extractor`` at it.
    """

    def __init__(
        self,
        api_key: str | None,
        model: str = "~anthropic/claude-sonnet-latest",
        base_url: str = "https://openrouter.ai/api/v1",
        timeout: float = 60.0,
    ):
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY is required for claude_vision extractor")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def extract(self, photo_urls: list[str]) -> ExtractedField:
        content: list[dict[str, Any]] = [{"type": "text", "text": _DEFAULT_SYSTEM_PROMPT}]
        for url in photo_urls:
            content.append({"type": "image_url", "image_url": {"url": url}})

        messages = [{"role": "user", "content": content}]

        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://warehouse-receiving-api.onrender.com",
                    "X-Title": "Warehouse Receiving",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "max_tokens": 1024,
                    "temperature": 0.1,
                },
                timeout=self.timeout,
            )
        except httpx.TimeoutException as exc:
            raise RuntimeError("Claude vision request timed out") from exc
        except httpx.RequestError as exc:
            raise RuntimeError(f"Claude vision request failed: {exc}") from exc

        if response.status_code != 200:
            raise RuntimeError(
                f"Claude vision returned {response.status_code}: {response.text}"
            )

        data = response.json()
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise RuntimeError(f"Unexpected OpenRouter response shape: {data}") from exc

        return self._parse_json(text)

    def _parse_json(self, text: str) -> ExtractedField:
        # Strip markdown code fences if Claude wraps JSON in ```json ... ```
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Claude returned invalid JSON: {text}") from exc

        return ExtractedField.model_validate(parsed)
