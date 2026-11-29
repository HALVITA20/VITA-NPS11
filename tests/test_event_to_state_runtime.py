
from datetime import datetime, timedelta, timezone

import pytest

from vita_nps11.character_experience_pipeline import (
    CharacterExperiencePipeline,
)
from vita_nps11.consequence_effect_resolver import (
    ConsequenceEffectResolver,
    ConsequenceEffectRule,
)
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import EffectOperation
from vita_nps11.domain.events import (
    EventParticipant,
    ParticipantRole,
    WorldEvent,
)
from vita_nps11.event_interpretation_policy import (
    EventInterpretationPolicy,
    UnknownEventInterpretationError,
    create_betrayal_policy,
)
from vita_nps11.event_to_state_runtime import (
    EventToStateRuntime,
)
from vita_nps11.storage.character_state_store import (
    SQLiteCharacterStateStore,
)


def make_event(
    *,
    event_id="event-betrayal-001",
    event_type="betrayal",
):
    occurred_at = datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc)

    return WorldEvent(
        event_id=event_id,
        event_type=event_type,
        occurred_at=occurred_at,
        description="A betrayal took place in the settlement.",
        participants=(
            EventParticipant(
                character_id="victim",
                role=ParticipantRole.VICTIM,
            ),
            EventParticipant(
                character_id="perpetrator",
                role=ParticipantRole.PERPETRATOR,
            ),
            EventParticipant(
                character_id="witness",
                role=ParticipantRole.WITNESS,
            ),
        ),
    )


def make_resolver():
    return ConsequenceEffectResolver(
        rules={
            "betrayal_trust_breach": ConsequenceEffectRule(
                consequence_type="betrayal_trust_breach",
                state_key="trust",
                operation=EffectOperation.ADD,
                value=-0.5,
            ),
            "betrayal_responsibility": ConsequenceEffectRule(
                consequence_type="betrayal_responsibility",
                state_key="guilt",
                operation=EffectOperation.ADD,
                value=0.4,
            ),
            "betrayal_witnessed": ConsequenceEffectRule(
                consequence_type="betrayal_witnessed",
                state_key="trust",
                operation=EffectOperation.ADD,
                value=-0.3,
            ),
        }
    )


def make_initial_state(character_id):
    relationships = {
        "victim": {"trust": 0.8},
        "perpetrator": {"trust": 0.8},
        "witness": {"trust": 0.8},
    }
    relationships.pop(character_id)

    return CharacterState(
        character_id=character_id,
        values={"guilt": 0.0},
        relationships=relationships,
    )


@pytest.fixture
def store():
    database = SQLiteCharacterStateStore()
    yield database
    database.close()


@pytest.fixture
def runtime(store):
    pipeline = CharacterExperiencePipeline(
        store=store,
        effect_resolver=make_resolver(),
    )

    return EventToStateRuntime(
        pipeline=pipeline,
        state_store=store,
        policy=create_betrayal_policy(),
        initial_state_factory=make_initial_state,
    )


def test_runtime_processes_event_for_all_participants(runtime, store):
    event = make_event()

    result = runtime.process_event(
        event,
        now=event.occurred_at + timedelta(minutes=1),
    )

    assert result.event_id == event.event_id
    assert len(result.character_results) == 3

    assert {
        item.character_id
        for item in result.character_results
    } == {"victim", "perpetrator", "witness"}

    states = result.states

    assert states["victim"].relationships["perpetrator"]["trust"] == (
        pytest.approx(0.4)
    )
    assert states["perpetrator"].values["guilt"] == pytest.approx(0.32)
    assert states["witness"].relationships["perpetrator"]["trust"] == (
        pytest.approx(0.62)
    )

    assert store.verify_event_chain()

    for character_id in ("victim", "perpetrator", "witness"):
        assert store.get_character_state(character_id) == states[character_id]
        assert len(store.traces_for_character(character_id)) == 1
        assert len(store.consequences_for_character(character_id)) == 1


def test_runtime_retry_does_not_duplicate_experience_or_effects(
    runtime,
    store,
):
    event = make_event()
    now = event.occurred_at + timedelta(minutes=1)

    first = runtime.process_event(event, now=now)
    second = runtime.process_event(event, now=now)

    assert first.states == second.states

    for character_id in ("victim", "perpetrator", "witness"):
        assert len(store.traces_for_character(character_id)) == 1
        assert len(store.consequences_for_character(character_id)) == 1
        assert store.get_character_state(character_id) == first.states[
            character_id
        ]

    assert len(store.all_events()) == 1
    assert store.verify_event_chain()


def test_runtime_rejects_unknown_event_before_persisting_anything(
    runtime,
    store,
):
    event = make_event(event_type="unknown_event")

    with pytest.raises(UnknownEventInterpretationError):
        runtime.process_event(
            event,
            now=event.occurred_at + timedelta(minutes=1),
        )

    assert store.all_events() == ()
    assert store.verify_event_chain()

    for character_id in ("victim", "perpetrator", "witness"):
        assert store.traces_for_character(character_id) == ()
        assert store.consequences_for_character(character_id) == ()
        assert store.get_character_state(character_id) is None


def test_runtime_rejects_ambiguous_target_before_persisting():
    from vita_nps11.domain.events import EventParticipant
    from vita_nps11.event_interpretation_policy import (
        AmbiguousInterpretationTargetError,
    )

    store = SQLiteCharacterStateStore()

    try:
        pipeline = CharacterExperiencePipeline(
            store=store,
            effect_resolver=make_resolver(),
        )
        runtime = EventToStateRuntime(
            pipeline=pipeline,
            state_store=store,
            policy=create_betrayal_policy(),
            initial_state_factory=make_initial_state,
        )

        event = make_event()
        ambiguous_event = WorldEvent(
            event_id="event-ambiguous",
            event_type="betrayal",
            occurred_at=event.occurred_at,
            description=event.description,
            participants=(
                EventParticipant(
                    character_id="victim",
                    role=ParticipantRole.VICTIM,
                ),
                EventParticipant(
                    character_id="perpetrator-a",
                    role=ParticipantRole.PERPETRATOR,
                ),
                EventParticipant(
                    character_id="perpetrator-b",
                    role=ParticipantRole.PERPETRATOR,
                ),
                EventParticipant(
                    character_id="witness",
                    role=ParticipantRole.WITNESS,
                ),
            ),
        )

        with pytest.raises(AmbiguousInterpretationTargetError):
            runtime.process_event(
                ambiguous_event,
                now=event.occurred_at + timedelta(minutes=1),
            )

        assert store.all_events() == ()
        assert store.verify_event_chain()
    finally:
        store.close()


def test_runtime_restores_state_and_preserves_retry_after_reopen(
    tmp_path,
):
    database_path = tmp_path / "event_runtime_recovery.db"
    event = make_event()
    now = event.occurred_at + timedelta(minutes=1)

    first_store = SQLiteCharacterStateStore(database_path)

    try:
        first_pipeline = CharacterExperiencePipeline(
            store=first_store,
            effect_resolver=make_resolver(),
        )
        first_runtime = EventToStateRuntime(
            pipeline=first_pipeline,
            state_store=first_store,
            policy=create_betrayal_policy(),
            initial_state_factory=make_initial_state,
        )

        first_result = first_runtime.process_event(event, now=now)
    finally:
        first_store.close()

    second_store = SQLiteCharacterStateStore(database_path)

    try:
        second_pipeline = CharacterExperiencePipeline(
            store=second_store,
            effect_resolver=make_resolver(),
        )
        second_runtime = EventToStateRuntime(
            pipeline=second_pipeline,
            state_store=second_store,
            policy=create_betrayal_policy(),
            initial_state_factory=make_initial_state,
        )

        retried_result = second_runtime.process_event(event, now=now)

        assert retried_result.states == first_result.states

        for character_id in ("victim", "perpetrator", "witness"):
            assert second_store.get_character_state(character_id) == (
                first_result.states[character_id]
            )
            assert len(second_store.traces_for_character(character_id)) == 1
            assert len(
                second_store.consequences_for_character(character_id)
            ) == 1

        assert len(second_store.all_events()) == 1
        assert second_store.verify_event_chain()
    finally:
        second_store.close()


def test_runtime_requires_shared_pipeline_store(store):
    other_store = SQLiteCharacterStateStore()

    try:
        pipeline = CharacterExperiencePipeline(
            store=store,
            effect_resolver=make_resolver(),
        )

        with pytest.raises(ValueError, match="same state store"):
            EventToStateRuntime(
                pipeline=pipeline,
                state_store=other_store,
                policy=create_betrayal_policy(),
            )
    finally:
        other_store.close()


def test_runtime_forwards_external_context_tags_to_memory_recall(
    runtime,
    monkeypatch,
):
    event = make_event()
    now = event.occurred_at + timedelta(minutes=1)
    requested_context = ("urgent", "political_context")
    observed_contexts = []
    original_recall = runtime.pipeline.memory_engine.recall

    def recording_recall(
        character_id,
        *,
        now,
        context_tags=(),
        limit=10,
    ):
        observed_contexts.append((character_id, context_tags))
        return original_recall(
            character_id,
            now=now,
            context_tags=context_tags,
            limit=limit,
        )

    monkeypatch.setattr(
        runtime.pipeline.memory_engine,
        "recall",
        recording_recall,
    )

    runtime.process_event(
        event,
        now=now,
        context_tags=requested_context,
    )

    assert observed_contexts == [
        ("victim", requested_context),
        ("perpetrator", requested_context),
        ("witness", requested_context),
    ]
