"""Gemini adapter (free tier). Verified live 2026-12-04 against
/v1beta/models/gemini-3.5-flash-lite:generateContent (x-goog-api-key header).

Unpaid Gemini quota lets Google use submitted content to improve its products
(https://aistudio.google.com/docs/terms), so only guarded generic idea text may
be sent. The key is read from the environment by the caller and passed in.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

from .base import ProviderError, ProviderRequest, ProviderResponse

Transport = Callable[[urllib.request.Request, float], bytes]


def _urlopen(req: urllib.request.Request, timeout: float) -> bytes:
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed https host)
        return r.read()


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str, transport: Transport = _urlopen):
        if not api_key or not model:
            raise ValueError("api_key and model are required")
        self._key, self.model, self._transport = api_key, model, transport

    def generate(self, request: ProviderRequest, timeout_s: float) -> ProviderResponse:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {
            "contents": [{"parts": [{"text": f"{request.instruction}\n\n{request.idea_text}"}]}],
            "generationConfig": {"maxOutputTokens": request.max_output_tokens},
        }
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "x-goog-api-key": self._key})
        try:
            data = json.loads(self._transport(req, timeout_s))
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            usage = data.get("usageMetadata", {})
        except urllib.error.HTTPError as e:
            raise ProviderError(f"gemini failed: HTTP {e.code}") from None  # status only, never the key or URL
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as e:
            raise ProviderError(f"gemini failed: {type(e).__name__}") from None  # never echo the key or URL
        return ProviderResponse("gemini", self.model, text,
                                int(usage.get("promptTokenCount", 0)), int(usage.get("candidatesTokenCount", 0)))
