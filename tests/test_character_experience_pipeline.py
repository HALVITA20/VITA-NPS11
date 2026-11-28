
from datetime import datetime, timedelta, timezone

import pytest

from vita_nps11.character_experience_pipeline import (
    CharacterExperiencePipeline,
)
from vita_nps11.consequence_effect_resolver import (
    ConsequenceEffectResolver,
    ConsequenceEffectRule,
)
from vita_nps11.consequence_engine import ConsequenceProposal
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import EffectOperation
from vita_nps11.domain.events import (
    EventParticipant,
    ParticipantRole,
    WorldEvent,
)
from vita_nps11.domain.perception import (
    PerceptionRecord,
    PerceptionSource,
)
from vita_nps11.storage.character_state_store import (
    SQLiteCharacterStateStore,
)
from vita_nps11.storage.sqlite_store import SQLiteStore


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def make_event() -> WorldEvent:
    return WorldEvent(
        event_id="EVT-COORDINATOR-001",
        event_type="betrayal",
        occurred_at=NOW,
        description="A trusted companion betrayed the character.",
        participants=(
            EventParticipant(
                "victim",
                ParticipantRole.VICTIM,
            ),
            EventParticipant(
                "traitor",
                ParticipantRole.PERPETRATOR,
            ),
        ),
    )


def make_perception(**overrides) -> PerceptionRecord:
    values = {
        "trace_id": "TRACE-COORDINATOR-001",
        "character_id": "victim",
        "event_id": "EVT-COORDINATOR-001",
        "source": PerceptionSource.DIRECT,
        "summary": "I experienced betrayal by someone I trusted.",
        "observed_at": NOW + timedelta(minutes=1),
        "salience": 0.9,
        "confidence": 0.95,
        "context_tags": ("betrayal", "trust"),
        "subject_character_id": "traitor",
    }
    values.update(overrides)
    return PerceptionRecord(**values)


def make_proposal(**overrides) -> ConsequenceProposal:
    values = {
        "consequence_id": "CONSEQ-COORDINATOR-001",
        "character_id": "victim",
        "source_trace_id": "TRACE-COORDINATOR-001",
        "consequence_type": "relationship_change",
        "description": "Trust toward the traitor has been damaged.",
        "created_at": NOW + timedelta(minutes=2),
        "strength": 0.8,
        "target_character_id": "traitor",
    }
    values.update(overrides)
    return ConsequenceProposal(**values)


def make_initial_state() -> CharacterState:
    return CharacterState(
        character_id="victim",
        values={
            "confidence": 0.7,
            "fear": 0.2,
        },
        relationships={
            "traitor": {
                "trust": 0.8,
            }
        },
    )


def make_resolver() -> ConsequenceEffectResolver:
    return ConsequenceEffectResolver(
        {
            "relationship_change": ConsequenceEffectRule(
                consequence_type="relationship_change",
                state_key="trust",
                operation=EffectOperation.ADD,
                value=-0.5,
            )
        }
    )


def make_pipeline(store) -> CharacterExperiencePipeline:
    return CharacterExperiencePipeline(
        store=store,
        effect_resolver=make_resolver(),
    )


def process(pipeline, **overrides):
    values = {
        "event": make_event(),
        "perception": make_perception(),
        "proposal": make_proposal(),
        "initial_state": make_initial_state(),
        "now": NOW + timedelta(minutes=5),
        "context_tags": ("trust",),
        "recall_limit": 10,
    }
    values.update(overrides)
    return pipeline.process_experience(**values)


def test_pipeline_processes_complete_character_experience(
    tmp_path,
):
    store = SQLiteCharacterStateStore(
        tmp_path / "coordinator_success.sqlite3"
    )

    try:
        pipeline = make_pipeline(store)

        result = process(pipeline)

        assert result.event_was_new is True
        assert result.memory_was_new is True
        assert result.consequence_was_new is True

        assert len(result.recalled_memories) == 1
        assert (
            result.recalled_memories[0].trace.trace_id
            == "TRACE-COORDINATOR-001"
        )

        assert (
            result.consequence.consequence_id
            == "CONSEQ-COORDINATOR-001"
        )

        assert (
            result.effect.consequence_id
            == result.consequence.consequence_id
        )
        assert result.effect.value == pytest.approx(-0.4)
        assert result.effect.operation is EffectOperation.ADD

        assert result.state.relationship_value_for(
            "traitor",
            "trust",
        ) == pytest.approx(0.4)

        assert (
            store.get_character_state("victim")
            == result.state
        )

        assert store.verify_event_chain() is True

    finally:
        store.close()


def test_identical_experience_retry_is_idempotent(
    tmp_path,
):
    store = SQLiteCharacterStateStore(
        tmp_path / "coordinator_retry.sqlite3"
    )

    try:
        pipeline = make_pipeline(store)

        first = process(pipeline)
        second = process(pipeline)

        assert first.event_was_new is True
        assert first.memory_was_new is True
        assert first.consequence_was_new is True

        assert second.event_was_new is False
        assert second.memory_was_new is False
        assert second.consequence_was_new is False

        assert second.effect == first.effect
        assert second.consequence == first.consequence
        assert second.state == first.state

        assert second.state.relationship_value_for(
            "traitor",
            "trust",
        ) == pytest.approx(0.4)

        assert (
            store.get_character_state("victim")
            == first.state
        )

        assert len(
            store.consequences_for_character("victim")
        ) == 1

        assert len(
            store.traces_for_character("victim")
        ) == 1

    finally:
        store.close()


def test_pipeline_rejects_perception_for_another_event(
    tmp_path,
):
    store = SQLiteCharacterStateStore(
        tmp_path / "coordinator_event_mismatch.sqlite3"
    )

    try:
        pipeline = make_pipeline(store)

        perception = make_perception(
            event_id="EVT-OTHER",
        )

        with pytest.raises(ValueError):
            process(
                pipeline,
                perception=perception,
            )

        assert store.get_event(
            "EVT-COORDINATOR-001"
        ) is None

    finally:
        store.close()


def test_pipeline_rejects_proposal_for_another_character(
    tmp_path,
):
    store = SQLiteCharacterStateStore(
        tmp_path / "coordinator_character_mismatch.sqlite3"
    )

    try:
        pipeline = make_pipeline(store)

        proposal = make_proposal(
            character_id="another_character",
        )

        with pytest.raises(ValueError):
            process(
                pipeline,
                proposal=proposal,
            )

        assert store.get_event(
            "EVT-COORDINATOR-001"
        ) is None

    finally:
        store.close()


def test_pipeline_rejects_state_for_another_character(
    tmp_path,
):
    store = SQLiteCharacterStateStore(
        tmp_path / "coordinator_state_mismatch.sqlite3"
    )

    try:
        pipeline = make_pipeline(store)

        wrong_state = CharacterState(
            character_id="another_character",
            values={},
            relationships={},
        )

        with pytest.raises(ValueError):
            process(
                pipeline,
                initial_state=wrong_state,
            )

        assert store.get_event(
            "EVT-COORDINATOR-001"
        ) is None

    finally:
        store.close()


def test_pipeline_rejects_naive_processing_datetime(
    tmp_path,
):
    store = SQLiteCharacterStateStore(
        tmp_path / "coordinator_naive_datetime.sqlite3"
    )

    try:
        pipeline = make_pipeline(store)

        with pytest.raises(ValueError):
            process(
                pipeline,
                now=datetime(2026, 11, 28, 12, 5),
            )

        assert store.get_event(
            "EVT-COORDINATOR-001"
        ) is None

    finally:
        store.close()


def test_pipeline_rejects_plain_store_without_atomic_effect_support(
    tmp_path,
):
    store = SQLiteStore(
        tmp_path / "coordinator_plain_store.sqlite3"
    )

    try:
        with pytest.raises(TypeError):
            make_pipeline(store)

    finally:
        store.close()


def test_pipeline_rejects_invalid_effect_resolver(
    tmp_path,
):
    store = SQLiteCharacterStateStore(
        tmp_path / "coordinator_invalid_resolver.sqlite3"
    )

    try:
        with pytest.raises(TypeError):
            CharacterExperiencePipeline(
                store=store,
                effect_resolver=object(),
            )

    finally:
        store.close()
