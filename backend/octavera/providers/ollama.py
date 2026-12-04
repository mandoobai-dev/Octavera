"""Ollama adapter (local inference). Needs a machine running Ollama, so it stays
a documented fallback until one exists. Not verified against a live server."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

from .base import ProviderError, ProviderRequest, ProviderResponse
from .gemini import _urlopen

Transport = Callable[[urllib.request.Request, float], bytes]


class OllamaProvider:
    name = "ollama"

    def __init__(self, model: str, host: str = "http://localhost:11434", transport: Transport = _urlopen):
        if not model:
            raise ValueError("model is required")
        self.model, self._host, self._transport = model, host.rstrip("/"), transport

    def generate(self, request: ProviderRequest, timeout_s: float) -> ProviderResponse:
        body = {"model": self.model, "prompt": f"{request.instruction}\n\n{request.idea_text}", "stream": False,
                "options": {"num_predict": request.max_output_tokens}}
        req = urllib.request.Request(f"{self._host}/api/generate", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            data = json.loads(self._transport(req, timeout_s))
            text = data["response"]
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as e:
            raise ProviderError(f"ollama failed: {type(e).__name__}") from None
        return ProviderResponse("ollama", self.model, text, int(data.get("prompt_eval_count", 0)),
                                int(data.get("eval_count", 0)))
