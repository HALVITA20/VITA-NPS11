"""Ollama chat adapter using only Python's standard library.

This adapter is optional. Core event and memory code does not depend on Ollama.
No fallback text is fabricated when the model is unavailable: a ProviderError
is raised so callers can distinguish model failure from a real response.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from vita_nps11.providers.base import (
    ChatMessage,
    GenerationOptions,
    GenerationResult,
    ProviderError,
)


class OllamaChatProvider:
    def __init__(
        self,
        model: str = "qwen2.5:7b",
        base_url: str = "http://localhost:11434",
        timeout_seconds: float = 60.0,
    ) -> None:
        if not model.strip():
            raise ValueError("model must not be empty")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def generate(
        self,
        messages: tuple[ChatMessage, ...],
        options: GenerationOptions | None = None,
    ) -> GenerationResult:
        if not messages:
            raise ValueError("at least one chat message is required")

        opts = options or GenerationOptions()
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": message.role.value, "content": message.content}
                for message in messages
            ],
            "options": {
                "temperature": opts.temperature,
                "num_predict": opts.max_tokens,
                "num_ctx": opts.context_window,
            },
        }
        request = Request(
            url=f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise ProviderError(f"Ollama returned HTTP {exc.code}: {detail}") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise ProviderError(f"Ollama is unavailable: {exc}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProviderError("Ollama returned invalid JSON") from exc

        message = data.get("message") or {}
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("Ollama response did not contain message.content")

        return GenerationResult(
            content=content,
            provider="ollama",
            model=data.get("model", self.model),
            generated_at=datetime.now(timezone.utc),
            prompt_tokens=data.get("prompt_eval_count"),
            completion_tokens=data.get("eval_count"),
            duration_ns=data.get("total_duration"),
        )
