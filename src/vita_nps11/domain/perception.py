
"""Character-specific observations of objective world events."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from math import isfinite


class PerceptionSource(str, Enum):
    DIRECT = "direct"
    WITNESSED = "witnessed"
    TESTIMONY = "testimony"
    DOCUMENT = "document"
    INFERENCE = "inference"


@dataclass(frozen=True, slots=True)
class PerceptionRecord:
    """An observation received by one character, not a world-truth record.

    `summary` contains only information available to this character.
    It must not be filled automatically with the full objective event description.
    """

    trace_id: str
    character_id: str
    event_id: str
    source: PerceptionSource
    summary: str
    observed_at: datetime
    salience: float = 0.5
    confidence: float = 1.0
    context_tags: tuple[str, ...] = ()
    subject_character_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("trace_id", "character_id", "event_id", "summary"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")

        if not isinstance(self.observed_at, datetime):
            raise TypeError("observed_at must be a datetime")
        if self.observed_at.tzinfo is None or self.observed_at.utcoffset() is None:
            raise ValueError("observed_at must be timezone-aware")

        for name in ("salience", "confidence"):
            value = getattr(self, name)

            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{name} must be numeric")

            if not isfinite(value):
                raise ValueError(f"{name} must be finite")
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be within [0, 1]")

        if not isinstance(self.source, PerceptionSource):
            raise TypeError("source must be a PerceptionSource")

        if not isinstance(self.context_tags, tuple):
            raise TypeError("context_tags must be a tuple of strings")

        for index, tag in enumerate(self.context_tags):
            if not isinstance(tag, str):
                raise TypeError(
                    f"context_tags[{index}] must be a string"
                )

        if self.subject_character_id is not None:
            if not isinstance(self.subject_character_id, str):
                raise TypeError(
                    "subject_character_id must be a string or None"
                )
            if not self.subject_character_id.strip():
                raise ValueError(
                    "subject_character_id must be a non-empty string when provided"
                )

        normalized = tuple(
            sorted({
                tag.strip().casefold()
                for tag in self.context_tags
                if tag.strip()
            })
        )
        object.__setattr__(self, "context_tags", normalized)
