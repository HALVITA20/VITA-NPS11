
from dataclasses import replace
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


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def make_event():
    return WorldEvent(
        event_id="EVT-CAUSAL-001",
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


def make_perception():
    return PerceptionRecord(
        trace_id="TRACE-CAUSAL-001",
        character_id="victim",
        event_id="EVT-CAUSAL-001",
        source=PerceptionSource.DIRECT,
        summary="I experienced betrayal by someone I trusted.",
        observed_at=NOW + timedelta(minutes=1),
        salience=0.9,
        confidence=0.95,
        context_tags=("betrayal", "trust"),
        subject_character_id="traitor",
    )


def make_proposal():
    return ConsequenceProposal(
        consequence_id="CONSEQ-CAUSAL-001",
        character_id="victim",
        source_trace_id="TRACE-CAUSAL-001",
        consequence_type="relationship_change",
        description="Trust toward the traitor has been damaged.",
        created_at=NOW + timedelta(minutes=3),
        strength=0.8,
        target_character_id="traitor",
    )


def make_initial_state():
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


def make_resolver():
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


def make_pipeline(store):
    return CharacterExperiencePipeline(
        store=store,
        effect_resolver=make_resolver(),
    )


def assert_store_is_empty(store):
    assert store.all_events() == ()
    assert store.traces_for_character("victim") == ()
    assert store.traces_for_character("other") == ()
    assert store.consequences_for_character("victim") == ()
    assert store.consequences_for_character("other") == ()


def test_complete_causal_trace_survives_database_reopen_and_retry(
    tmp_path,
):
    database_path = tmp_path / "causal_trace.sqlite3"

    event = make_event()
    perception = make_perception()
    proposal = make_proposal()
    initial_state = make_initial_state()
    now = NOW + timedelta(minutes=5)

    first_store = SQLiteCharacterStateStore(database_path)

    try:
        first_pipeline = make_pipeline(first_store)

        first_result = first_pipeline.process_experience(
            event=event,
            perception=perception,
            proposal=proposal,
            initial_state=initial_state,
            now=now,
            context_tags=perception.context_tags,
        )

        assert first_result.event_was_new is True
        assert first_result.memory_was_new is True
        assert first_result.consequence_was_new is True

        assert first_store.get_event(event.event_id) == event

        stored_traces = first_store.traces_for_character("victim")

        assert len(stored_traces) == 1

        stored_trace = stored_traces[0].record

        assert stored_trace == perception
        assert stored_trace.event_id == event.event_id
        assert stored_trace.character_id == "victim"

        stored_consequences = (
            first_store.consequences_for_character("victim")
        )

        assert len(stored_consequences) == 1

        stored_consequence = stored_consequences[0]

        assert stored_consequence == first_result.consequence
        assert stored_consequence.source_event_id == event.event_id
        assert stored_consequence.source_trace_id == perception.trace_id
        assert stored_consequence.character_id == perception.character_id

        effect = first_result.effect

        assert effect == make_resolver().resolve(stored_consequence)
        assert effect.consequence_id == stored_consequence.consequence_id
        assert effect.character_id == stored_consequence.character_id
        assert effect.target_character_id == "traitor"
        assert effect.state_key == "trust"
        assert effect.operation is EffectOperation.ADD
        assert effect.value == pytest.approx(-0.4)
        assert effect.created_at == stored_consequence.created_at

        assert first_result.state.relationship_value_for(
            "traitor",
            "trust",
        ) == pytest.approx(0.4)

        assert (
            first_store.get_character_state("victim")
            == first_result.state
        )

        assert first_store.verify_event_chain() is True
        assert first_store.verify_event_chronology() is True

    finally:
        first_store.close()

    second_store = SQLiteCharacterStateStore(database_path)

    try:
        second_pipeline = make_pipeline(second_store)

        restored_event = second_store.get_event(event.event_id)

        assert restored_event == event

        restored_traces = second_store.traces_for_character("victim")

        assert len(restored_traces) == 1

        restored_trace = restored_traces[0].record

        assert restored_trace == perception
        assert restored_trace.event_id == restored_event.event_id

        restored_consequences = (
            second_store.consequences_for_character("victim")
        )

        assert len(restored_consequences) == 1

        restored_consequence = restored_consequences[0]

        assert restored_consequence == first_result.consequence
        assert restored_consequence.source_event_id == restored_event.event_id
        assert restored_consequence.source_trace_id == restored_trace.trace_id

        restored_effect = make_resolver().resolve(
            restored_consequence
        )

        assert restored_effect == first_result.effect

        restored_state = second_store.get_character_state("victim")

        assert restored_state == first_result.state
        assert restored_state.relationship_value_for(
            "traitor",
            "trust",
        ) == pytest.approx(0.4)

        retried_result = second_pipeline.process_experience(
            event=event,
            perception=perception,
            proposal=proposal,
            initial_state=initial_state,
            now=now,
            context_tags=perception.context_tags,
        )

        assert retried_result.event_was_new is False
        assert retried_result.memory_was_new is False
        assert retried_result.consequence_was_new is False

        assert retried_result.consequence == restored_consequence
        assert retried_result.effect == restored_effect
        assert retried_result.state == restored_state

        assert len(second_store.all_events()) == 1
        assert len(second_store.traces_for_character("victim")) == 1
        assert len(second_store.consequences_for_character("victim")) == 1

        assert (
            second_store.get_character_state("victim")
            == restored_state
        )

        assert second_store.verify_event_chain() is True
        assert second_store.verify_event_chronology() is True

    finally:
        second_store.close()


def test_pipeline_rejects_perception_linked_to_another_event_without_writes():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)

        invalid_perception = replace(
            make_perception(),
            event_id="EVT-OTHER-001",
        )

        with pytest.raises(
            ValueError,
            match="perception event_id must match",
        ):
            pipeline.process_experience(
                event=make_event(),
                perception=invalid_perception,
                proposal=make_proposal(),
                initial_state=make_initial_state(),
                now=NOW + timedelta(minutes=5),
                context_tags=("betrayal",),
            )

        assert_store_is_empty(store)

    finally:
        store.close()


def test_pipeline_rejects_consequence_for_another_character_without_writes():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)

        invalid_proposal = replace(
            make_proposal(),
            character_id="other",
        )

        with pytest.raises(
            ValueError,
            match="perception and proposal must belong to the same character",
        ):
            pipeline.process_experience(
                event=make_event(),
                perception=make_perception(),
                proposal=invalid_proposal,
                initial_state=make_initial_state(),
                now=NOW + timedelta(minutes=5),
                context_tags=("betrayal",),
            )

        assert_store_is_empty(store)

    finally:
        store.close()


def test_pipeline_rejects_consequence_linked_to_another_trace_without_writes():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)

        invalid_proposal = replace(
            make_proposal(),
            source_trace_id="TRACE-OTHER-001",
        )

        with pytest.raises(
            ValueError,
            match="proposal source_trace_id must match the perception",
        ):
            pipeline.process_experience(
                event=make_event(),
                perception=make_perception(),
                proposal=invalid_proposal,
                initial_state=make_initial_state(),
                now=NOW + timedelta(minutes=5),
                context_tags=("betrayal",),
            )

        assert_store_is_empty(store)

    finally:
        store.close()


def test_pipeline_rejects_initial_state_for_another_character_without_writes():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)

        invalid_state = CharacterState(
            character_id="other",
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

        with pytest.raises(
            ValueError,
            match="initial_state must belong to the proposal character",
        ):
            pipeline.process_experience(
                event=make_event(),
                perception=make_perception(),
                proposal=make_proposal(),
                initial_state=invalid_state,
                now=NOW + timedelta(minutes=5),
                context_tags=("betrayal",),
            )

        assert_store_is_empty(store)

    finally:
        store.close()
