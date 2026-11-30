"""Regression tests for the character knowledge access boundary."""

from __future__ import annotations

from datetime import datetime, timezone
from inspect import signature

import pytest

from vita_nps11.character_knowledge_boundary import (
    CharacterKnowledge,
    CharacterKnowledgeAccessBoundary,
    KnowledgeBoundaryViolation,
)
from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource
from vita_nps11.memory.engine import RecalledMemory
from vita_nps11.memory.scoring import ScoreBreakdown


NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def make_trace(
    character_id: str,
    *,
    trace_id: str = "trace-1",
    source: PerceptionSource = PerceptionSource.WITNESSED,
) -> PerceptionRecord:
    return PerceptionRecord(
        trace_id=trace_id,
        character_id=character_id,
        event_id=f"event-{trace_id}",
        source=source,
        summary=f"Recorded information for {character_id}",
        observed_at=datetime(2026, 11, 30, 10, 0, tzinfo=timezone.utc),
        salience=0.8,
        confidence=0.7,
        context_tags=("Market", "Rumor"),
        subject_character_id="subject-1",
    )


def make_score(value: float = 0.42) -> ScoreBreakdown:
    return ScoreBreakdown(
        age_days=0.0,
        temporal_decay=1.0,
        salience=0.8,
        confidence=0.7,
        role_weight=1.0,
        source_weight=0.9,
        context_factor=0.75,
        final_score=value,
    )


def recalled(character_id: str, *, trace_id: str = "trace-1") -> RecalledMemory:
    return RecalledMemory(
        trace=make_trace(character_id, trace_id=trace_id),
        score=make_score(),
    )


class StubMemoryEngine:
    def __init__(self, results: tuple[RecalledMemory, ...]) -> None:
        self.results = results
        self.calls: list[tuple[tuple[object, ...], dict[str, object]]] = []

    def recall(self, *args: object, **kwargs: object) -> tuple[RecalledMemory, ...]:
        self.calls.append((args, kwargs))
        return self.results


def test_kab_001_constructs_with_valid_character_id() -> None:
    boundary = CharacterKnowledgeAccessBoundary(
        StubMemoryEngine(()),
        character_id="character-a",
    )

    assert isinstance(boundary, CharacterKnowledgeAccessBoundary)


@pytest.mark.parametrize("character_id", ["", " ", "\t", "\n"])
def test_kab_002_rejects_empty_character_id(character_id: str) -> None:
    with pytest.raises(ValueError, match="character_id"):
        CharacterKnowledgeAccessBoundary(
            StubMemoryEngine(()),
            character_id=character_id,
        )


@pytest.mark.parametrize("dependency", [None, object(), 42, "not-an-engine"])
def test_kab_003_rejects_dependency_without_recall(dependency: object) -> None:
    with pytest.raises(TypeError, match="recall"):
        CharacterKnowledgeAccessBoundary(
            dependency,
            character_id="character-a",
        )


def test_kab_004_returns_records_for_bound_character() -> None:
    engine = StubMemoryEngine((recalled("character-a"),))
    boundary = CharacterKnowledgeAccessBoundary(
        engine,
        character_id="character-a",
    )

    result = boundary.recall(now=NOW)

    assert len(result) == 1
    assert result[0].character_id == "character-a"


def test_kab_005_retrieval_for_two_characters_remains_separate() -> None:
    class FilteringMemoryEngine:
        def __init__(self) -> None:
            self.results = (
                recalled("character-a", trace_id="a-1"),
                recalled("character-b", trace_id="b-1"),
            )

        def recall(
            self,
            character_id: str,
            *,
            now: datetime,
            context_tags: tuple[str, ...] = (),
            limit: int = 10,
        ) -> tuple[RecalledMemory, ...]:
            del now, context_tags
            return tuple(
                item
                for item in self.results
                if item.trace.character_id == character_id
            )[:limit]

    engine = FilteringMemoryEngine()
    boundary_a = CharacterKnowledgeAccessBoundary(
        engine,
        character_id="character-a",
    )
    boundary_b = CharacterKnowledgeAccessBoundary(
        engine,
        character_id="character-b",
    )

    result_a = boundary_a.recall(now=NOW)
    result_b = boundary_b.recall(now=NOW)

    assert [item.character_id for item in result_a] == ["character-a"]
    assert [item.character_id for item in result_b] == ["character-b"]


def test_kab_006_public_recall_has_no_character_id_override() -> None:
    parameters = signature(
        CharacterKnowledgeAccessBoundary.recall
    ).parameters

    assert "character_id" not in parameters

    boundary = CharacterKnowledgeAccessBoundary(
        StubMemoryEngine(()),
        character_id="character-a",
    )
    with pytest.raises(TypeError):
        boundary.recall(now=NOW, character_id="character-b")  # type: ignore[call-arg]


def test_kab_007_cross_character_record_raises_boundary_violation() -> None:
    boundary = CharacterKnowledgeAccessBoundary(
        StubMemoryEngine((recalled("character-b"),)),
        character_id="character-a",
    )

    with pytest.raises(KnowledgeBoundaryViolation):
        boundary.recall(now=NOW)


def test_kab_008_cross_character_record_returns_no_partial_result() -> None:
    engine = StubMemoryEngine(
        (
            recalled("character-a", trace_id="valid-first"),
            recalled("character-b", trace_id="invalid-second"),
        )
    )
    boundary = CharacterKnowledgeAccessBoundary(
        engine,
        character_id="character-a",
    )

    with pytest.raises(KnowledgeBoundaryViolation):
        boundary.recall(now=NOW)


def test_kab_009_projection_excludes_world_event_and_event_id() -> None:
    boundary = CharacterKnowledgeAccessBoundary(
        StubMemoryEngine((recalled("character-a"),)),
        character_id="character-a",
    )

    item = boundary.recall(now=NOW)[0]

    assert isinstance(item, CharacterKnowledge)
    assert not hasattr(item, "event_id")
    assert not hasattr(item, "world_event")
    assert not hasattr(item, "stored_event")
    assert not hasattr(item, "store")
    assert not hasattr(item, "memory_engine")


@pytest.mark.parametrize(
    "source",
    [
        PerceptionSource.TESTIMONY,
        PerceptionSource.DOCUMENT,
        PerceptionSource.INFERENCE,
    ],
)
def test_kab_010_preserves_non_direct_source_classification(
    source: PerceptionSource,
) -> None:
    trace = make_trace("character-a", source=source)
    engine = StubMemoryEngine(
        (RecalledMemory(trace=trace, score=make_score()),)
    )
    boundary = CharacterKnowledgeAccessBoundary(
        engine,
        character_id="character-a",
    )

    assert boundary.recall(now=NOW)[0].source is source


def test_kab_011_preserves_context_tags_and_timestamp() -> None:
    trace = make_trace("character-a")
    engine = StubMemoryEngine(
        (RecalledMemory(trace=trace, score=make_score()),)
    )
    boundary = CharacterKnowledgeAccessBoundary(
        engine,
        character_id="character-a",
    )

    item = boundary.recall(now=NOW)[0]

    assert item.context_tags == trace.context_tags
    assert item.observed_at == trace.observed_at
    assert item.subject_character_id == trace.subject_character_id
    assert item.salience == trace.salience
    assert item.confidence == trace.confidence


def test_kab_012_empty_retrieval_returns_empty_tuple() -> None:
    boundary = CharacterKnowledgeAccessBoundary(
        StubMemoryEngine(()),
        character_id="character-a",
    )

    assert boundary.recall(now=NOW) == ()


def test_kab_013_forwards_retrieval_arguments_unchanged() -> None:
    engine = StubMemoryEngine(())
    boundary = CharacterKnowledgeAccessBoundary(
        engine,
        character_id="character-a",
    )
    tags = ("Market", "Rumor")

    boundary.recall(now=NOW, context_tags=tags, limit=4)

    args, kwargs = engine.calls[0]
    assert args == ("character-a",)
    assert kwargs == {
        "now": NOW,
        "context_tags": tags,
        "limit": 4,
    }


def test_kab_014_separate_boundaries_cannot_cross_retrieve() -> None:
    boundary_a = CharacterKnowledgeAccessBoundary(
        StubMemoryEngine((recalled("character-a"),)),
        character_id="character-a",
    )
    boundary_b = CharacterKnowledgeAccessBoundary(
        StubMemoryEngine((recalled("character-b"),)),
        character_id="character-b",
    )

    assert boundary_a.recall(now=NOW)[0].character_id == "character-a"
    assert boundary_b.recall(now=NOW)[0].character_id == "character-b"


def test_boundary_does_not_expose_public_store_or_engine_attributes() -> None:
    boundary = CharacterKnowledgeAccessBoundary(
        StubMemoryEngine(()),
        character_id="character-a",
    )

    assert not hasattr(boundary, "store")
    assert not hasattr(boundary, "memory_engine")
    assert not hasattr(boundary, "get_event")
    assert not hasattr(boundary, "all_events")
    assert not hasattr(boundary, "events_for_character")


def test_character_knowledge_is_immutable() -> None:
    boundary = CharacterKnowledgeAccessBoundary(
        StubMemoryEngine((recalled("character-a"),)),
        character_id="character-a",
    )
    item = boundary.recall(now=NOW)[0]

    with pytest.raises((AttributeError, TypeError)):
        item.character_id = "character-b"  # type: ignore[misc]
