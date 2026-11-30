"""Character-scoped projection of recalled memories.

This module provides an application-level data access boundary. It is not a
security sandbox: trusted code with unrestricted access to the process may
still access the underlying storage layer directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from typing import Any

from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource
from vita_nps11.memory.engine import RecalledMemory


class KnowledgeBoundaryViolation(RuntimeError):
    """Raised when the retrieval layer returns knowledge owned by another character."""


@dataclass(frozen=True, slots=True)
class CharacterKnowledge:
    """Restricted, immutable projection of one character's recalled perception.

    Deliberately excludes event_id, WorldEvent, StoredEvent and storage handles.
    The summary is the character-specific recorded perception, not an assertion
    about objective world truth.
    """

    trace_id: str
    character_id: str
    source: PerceptionSource
    summary: str
    observed_at: datetime
    salience: float
    confidence: float
    context_tags: tuple[str, ...]
    subject_character_id: str | None
    relevance_score: float

    def __post_init__(self) -> None:
        for name in ("trace_id", "character_id", "summary"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")

        if not isinstance(self.source, PerceptionSource):
            raise TypeError("source must be a PerceptionSource")

        if not isinstance(self.observed_at, datetime):
            raise TypeError("observed_at must be a datetime")
        if (
            self.observed_at.tzinfo is None
            or self.observed_at.utcoffset() is None
        ):
            raise ValueError("observed_at must be timezone-aware")

        if not isinstance(self.context_tags, tuple):
            raise TypeError("context_tags must be a tuple")
        if any(not isinstance(tag, str) for tag in self.context_tags):
            raise TypeError("context_tags must contain only strings")

        if self.subject_character_id is not None:
            if not isinstance(self.subject_character_id, str):
                raise TypeError("subject_character_id must be a string or None")

        for name in ("salience", "confidence", "relevance_score"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{name} must be numeric")
            if not isfinite(value):
                raise ValueError(f"{name} must be finite")
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be within [0, 1]")


class CharacterKnowledgeAccessBoundary:
    """A retrieval capability permanently bound to one character identity.

    The character-facing API has no character_id override. The trusted host
    creates one instance for the intended character and passes that instance
    to the corresponding consumer.
    """

    __slots__ = ("__memory_engine", "__character_id")

    def __init__(self, memory_engine: Any, *, character_id: str) -> None:
        if not isinstance(character_id, str) or not character_id.strip():
            raise ValueError("character_id must be a non-empty string")

        recall = getattr(memory_engine, "recall", None)
        if not callable(recall):
            raise TypeError("memory_engine must provide a callable recall method")

        self.__memory_engine = memory_engine
        self.__character_id = character_id

    def recall(
        self,
        *,
        now: datetime,
        context_tags: tuple[str, ...] = (),
        limit: int = 10,
    ) -> tuple[CharacterKnowledge, ...]:
        """Return only recalled records owned by this boundary's character.

        Input validation and ranking remain the responsibility of
        MemoryEngine.recall(). Ownership is independently checked here so a
        faulty or substituted retrieval implementation fails closed.
        """
        recalled = self.__memory_engine.recall(
            self.__character_id,
            now=now,
            context_tags=context_tags,
            limit=limit,
        )

        if not isinstance(recalled, tuple):
            raise TypeError("memory_engine.recall() must return a tuple")

        projected: list[CharacterKnowledge] = []
        for item in recalled:
            if not isinstance(item, RecalledMemory):
                raise TypeError(
                    "memory_engine.recall() must return RecalledMemory items"
                )

            trace = item.trace
            if not isinstance(trace, PerceptionRecord):
                raise TypeError(
                    "recalled memory trace must be a PerceptionRecord"
                )

            if trace.character_id != self.__character_id:
                raise KnowledgeBoundaryViolation(
                    "memory retrieval returned a record owned by another character"
                )

            score = item.score
            relevance_score = getattr(score, "final_score", None)
            if (
                isinstance(relevance_score, bool)
                or not isinstance(relevance_score, (int, float))
                or not isfinite(relevance_score)
                or not 0.0 <= relevance_score <= 1.0
            ):
                raise TypeError(
                    "recalled memory score must contain a finite final_score "
                    "within [0, 1]"
                )

            projected.append(
                CharacterKnowledge(
                    trace_id=trace.trace_id,
                    character_id=trace.character_id,
                    source=trace.source,
                    summary=trace.summary,
                    observed_at=trace.observed_at,
                    salience=trace.salience,
                    confidence=trace.confidence,
                    context_tags=trace.context_tags,
                    subject_character_id=trace.subject_character_id,
                    relevance_score=float(relevance_score),
                )
            )

        return tuple(projected)
