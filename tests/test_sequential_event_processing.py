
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
    create_betrayal_policy,
)
from vita_nps11.event_to_state_runtime import (
    EventToStateRuntime,
)
from vita_nps11.storage.character_state_store import (
    SQLiteCharacterStateStore,
)


def make_event(event_id, occurred_at):
    return WorldEvent(
        event_id=event_id,
        event_type="betrayal",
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


def make_runtime(store):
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


def process_event(runtime, event):
    return runtime.process_event(
        event,
        now=event.occurred_at + timedelta(minutes=1),
    )


def assert_accumulated_states(states):
    assert states["victim"].relationships["perpetrator"]["trust"] == (
        pytest.approx(0.0)
    )
    assert states["perpetrator"].values["guilt"] == pytest.approx(0.64)
    assert states["witness"].relationships["perpetrator"]["trust"] == (
        pytest.approx(0.44)
    )


def assert_two_event_records(store):
    assert len(store.all_events()) == 2
    assert store.verify_event_chain()

    for character_id in ("victim", "perpetrator", "witness"):
        assert len(store.traces_for_character(character_id)) == 2
        assert len(store.consequences_for_character(character_id)) == 2


def test_sequential_events_accumulate_character_state():
    store = SQLiteCharacterStateStore()

    try:
        runtime = make_runtime(store)

        first_event = make_event(
            event_id="betrayal-sequence-001",
            occurred_at=datetime(
                2026,
                11,
                28,
                10,
                0,
                tzinfo=timezone.utc,
            ),
        )
        second_event = make_event(
            event_id="betrayal-sequence-002",
            occurred_at=datetime(
                2026,
                11,
                28,
                11,
                0,
                tzinfo=timezone.utc,
            ),
        )

        first_result = process_event(runtime, first_event)

        assert first_result.states["victim"].relationships[
            "perpetrator"
        ]["trust"] == pytest.approx(0.4)

        assert first_result.states["perpetrator"].values[
            "guilt"
        ] == pytest.approx(0.32)

        assert first_result.states["witness"].relationships[
            "perpetrator"
        ]["trust"] == pytest.approx(0.62)

        second_result = process_event(runtime, second_event)

        assert_accumulated_states(second_result.states)

        for character_id in ("victim", "perpetrator", "witness"):
            assert store.get_character_state(character_id) == (
                second_result.states[character_id]
            )

        assert_two_event_records(store)

    finally:
        store.close()


def test_replaying_earlier_event_does_not_duplicate_or_revert_state():
    store = SQLiteCharacterStateStore()

    try:
        runtime = make_runtime(store)

        first_event = make_event(
            event_id="betrayal-replay-001",
            occurred_at=datetime(
                2026,
                11,
                28,
                10,
                0,
                tzinfo=timezone.utc,
            ),
        )
        second_event = make_event(
            event_id="betrayal-replay-002",
            occurred_at=datetime(
                2026,
                11,
                28,
                11,
                0,
                tzinfo=timezone.utc,
            ),
        )

        process_event(runtime, first_event)
        second_result = process_event(runtime, second_event)

        expected_states = second_result.states

        assert_accumulated_states(expected_states)

        replayed_first = process_event(runtime, first_event)

        assert replayed_first.states == expected_states

        for character_id in ("victim", "perpetrator", "witness"):
            assert store.get_character_state(character_id) == (
                expected_states[character_id]
            )

        assert_two_event_records(store)

    finally:
        store.close()


def test_sequential_event_history_survives_database_reopen(tmp_path):
    database_path = tmp_path / "sequential_event_history.db"

    first_event = make_event(
        event_id="betrayal-recovery-001",
        occurred_at=datetime(
            2026,
            11,
            28,
            10,
            0,
            tzinfo=timezone.utc,
        ),
    )
    second_event = make_event(
        event_id="betrayal-recovery-002",
        occurred_at=datetime(
            2026,
            11,
            28,
            11,
            0,
            tzinfo=timezone.utc,
        ),
    )

    first_store = SQLiteCharacterStateStore(database_path)

    try:
        first_runtime = make_runtime(first_store)

        process_event(first_runtime, first_event)
        second_result = process_event(first_runtime, second_event)

        expected_states = second_result.states

        assert_accumulated_states(expected_states)
        assert_two_event_records(first_store)

    finally:
        first_store.close()

    second_store = SQLiteCharacterStateStore(database_path)

    try:
        restored_runtime = make_runtime(second_store)

        assert_two_event_records(second_store)

        for character_id in ("victim", "perpetrator", "witness"):
            assert second_store.get_character_state(character_id) == (
                expected_states[character_id]
            )

        # Retry in reverse order: the earlier event must not
        # overwrite the state produced by the later event.
        replayed_second = process_event(
            restored_runtime,
            second_event,
        )
        replayed_first = process_event(
            restored_runtime,
            first_event,
        )

        assert replayed_second.states == expected_states
        assert replayed_first.states == expected_states

        assert_accumulated_states(replayed_first.states)
        assert_two_event_records(second_store)

        for character_id in ("victim", "perpetrator", "witness"):
            assert second_store.get_character_state(character_id) == (
                expected_states[character_id]
            )

    finally:
        second_store.close()
