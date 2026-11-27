"""Provider-neutral language-model contracts.

The provider returns generated text and metadata only. It has no access to
WorldEventLedger, MemoryEngine, or authoritative character/world state.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Protocol


class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: MessageRole
    content: str

    def __post_init__(self) -> None:
        if not isinstance(self.role, MessageRole):
            raise TypeError("role must be a MessageRole")
        if not self.content.strip():
            raise ValueError("message content must not be empty")


@dataclass(frozen=True, slots=True)
class GenerationOptions:
    temperature: float = 0.7
    max_tokens: int = 512
    context_window: int = 8192

    def __post_init__(self) -> None:
        if not 0.0 <= self.temperature <= 2.0:
            raise ValueError("temperature must be within [0, 2]")
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be positive")
        if self.context_window < 1:
            raise ValueError("context_window must be positive")


@dataclass(frozen=True, slots=True)
class GenerationResult:
    content: str
    provider: str
    model: str
    generated_at: datetime
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    duration_ns: int | None = None


class ProviderError(RuntimeError):
    """Raised when a configured model provider cannot complete a request."""


class LLMProvider(Protocol):
    def generate(
        self,
        messages: tuple[ChatMessage, ...],
        options: GenerationOptions | None = None,
    ) -> GenerationResult:
        ...
