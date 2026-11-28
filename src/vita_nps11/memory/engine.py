
"""Perspective-bound memory ingestion and retrieval."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from vita_nps11.domain.perception import (
    PerceptionRecord,
    PerceptionSource,
)
from vita_nps11.memory.scoring import (
    MemoryPolicy,
    ScoreBreakdown,
    score_memory,
)
from vita_nps11.storage.sqlite_store import (
    InvalidPerceptionError,
    SQLiteStore,
)


@dataclass(frozen=True, slots=True)
class RecalledMemory:
    trace: PerceptionRecord
    score: ScoreBreakdown


class MemoryEngine:
    """Stores character-specific observations separately from world truth.

    No LLM is required to record or retrieve memories. A model may later
    propose an interpretation, but it cannot write an objective world event.
    """

    def __init__(
        self,
        store: SQLiteStore,
        policy: MemoryPolicy | None = None,
    ) -> None:
        if policy is not None and not isinstance(policy, MemoryPolicy):
            raise TypeError("policy must be a MemoryPolicy or None")

        self.store = store
        self.policy = policy if policy is not None else MemoryPolicy()

    def remember(self, perception: PerceptionRecord) -> bool:
        if not isinstance(perception, PerceptionRecord):
            raise TypeError("perception must be a PerceptionRecord")

        event = self.store.get_event(perception.event_id)
        if event is None:
            raise KeyError(
                f"unknown world event: {perception.event_id}"
            )

        role = event.participant_role(perception.character_id)

        if perception.source in (
            PerceptionSource.DIRECT,
            PerceptionSource.WITNESSED,
        ):
            if role is None:
                raise InvalidPerceptionError(
                    "a direct or witnessed trace requires "
                    "recorded participation"
                )

        role_name = (
            role.value if role is not None else "not_participant"
        )
        role_weight = self.policy.role_weight(role_name)
        source_weight = self.policy.source_weight(
            perception.source.value
        )

        return self.store.add_memory_trace(
            perception,
            role_weight=role_weight,
            source_weight=source_weight,
        )

    def recall(
        self,
        character_id: str,
        *,
        now: datetime,
        context_tags: tuple[str, ...] = (),
        limit: int = 10,
    ) -> tuple[RecalledMemory, ...]:
        if not isinstance(character_id, str) or not character_id.strip():
            raise ValueError(
                "character_id must be a non-empty string"
            )

        if not isinstance(now, datetime):
            raise TypeError("now must be a datetime")

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware")

        if isinstance(limit, bool) or not isinstance(limit, int):
            raise TypeError("limit must be an integer")

        if limit < 1:
            raise ValueError("limit must be at least 1")

        if not isinstance(context_tags, tuple):
            raise TypeError("context_tags must be a tuple")

        for tag in context_tags:
            if not isinstance(tag, str):
                raise TypeError("each context tag must be a string")

        normalized_query_tags = tuple(
            sorted(
                {
                    tag.strip().casefold()
                    for tag in context_tags
                    if tag.strip()
                }
            )
        )

        results: list[RecalledMemory] = []

        for stored in self.store.traces_for_character(character_id):
            record = stored.record

            breakdown = score_memory(
                observed_at=record.observed_at,
                now=now,
                salience=record.salience,
                confidence=record.confidence,
                role_weight=stored.role_weight,
                source_weight=stored.source_weight,
                memory_tags=record.context_tags,
                query_tags=normalized_query_tags,
                policy=self.policy,
            )

            results.append(
                RecalledMemory(
                    trace=record,
                    score=breakdown,
                )
            )

        results.sort(
            key=lambda item: (
                item.score.final_score,
                item.trace.observed_at,
                item.trace.trace_id,
            ),
            reverse=True,
        )

        return tuple(results[:limit])
