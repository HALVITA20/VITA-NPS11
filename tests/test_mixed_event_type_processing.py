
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
    create_social_event_policy,
)
from vita_nps11.event_to_state_runtime import (
    EventToStateRuntime,
)
from vita_nps11.storage.character_state_store import (
    SQLiteCharacterStateStore,
)


def make_event(event_id, event_type, occurred_at):
    return WorldEvent(
        event_id=event_id,
        event_type=event_type,
        occurred_at=occurred_at,
        description=f"A social event of type {event_type} occurred.",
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
            "accepted_apology_trust_repair": ConsequenceEffectRule(
                consequence_type="accepted_apology_trust_repair",
                state_key="trust",
                operation=EffectOperation.ADD,
                value=0.4,
            ),
            "accepted_apology_responsibility_reduction": (
                ConsequenceEffectRule(
                    consequence_type=(
                        "accepted_apology_responsibility_reduction"
                    ),
                    state_key="guilt",
                    operation=EffectOperation.ADD,
                    value=-0.2,
                )
            ),
            "accepted_apology_witnessed": ConsequenceEffectRule(
                consequence_type="accepted_apology_witnessed",
                state_key="trust",
                operation=EffectOperation.ADD,
                value=0.2,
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
        policy=create_social_event_policy(),
        initial_state_factory=make_initial_state,
    )


@pytest.fixture
def store():
    database = SQLiteCharacterStateStore()
    yield database
    database.close()


@pytest.fixture
def runtime(store):
    return make_runtime(store)


def process_event(runtime, event):
    return runtime.process_event(
        event,
        now=event.occurred_at + timedelta(minutes=1),
    )


def make_event_sequence():
    first_time = datetime(
        2026,
        11,
        28,
        10,
        0,
        tzinfo=timezone.utc,
    )

    first_event = make_event(
        event_id="mixed-social-event-001",
        event_type="betrayal",
        occurred_at=first_time,
    )

    second_event = make_event(
        event_id="mixed-social-event-002",
        event_type="apology_accepted",
        occurred_at=first_time + timedelta(hours=1),
    )

    return first_event, second_event


def assert_mixed_event_state(states):
    assert states["victim"].relationships["perpetrator"]["trust"] == (
        pytest.approx(0.6)
    )

    assert states["perpetrator"].values["guilt"] == pytest.approx(0.22)

    assert states["witness"].relationships["perpetrator"]["trust"] == (
        pytest.approx(0.72)
    )


def assert_two_events_persisted(store):
    assert len(store.all_events()) == 2
    assert store.verify_event_chain()

    for character_id in ("victim", "perpetrator", "witness"):
        assert len(store.traces_for_character(character_id)) == 2
        assert len(store.consequences_for_character(character_id)) == 2


def test_social_policy_supports_betrayal_and_accepted_apology():
    policy = create_social_event_policy()

    assert policy.supported_event_types == (
        "apology_accepted",
        "betrayal",
    )

    for role in (
        ParticipantRole.VICTIM,
        ParticipantRole.PERPETRATOR,
        ParticipantRole.WITNESS,
    ):
        assert policy.resolve("betrayal", role).role is role
        assert policy.resolve("apology_accepted", role).role is role


def test_different_event_types_apply_opposing_effects_to_same_attributes(
    runtime,
    store,
):
    first_event, second_event = make_event_sequence()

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

    assert_mixed_event_state(second_result.states)

    for character_id in ("victim", "perpetrator", "witness"):
        assert store.get_character_state(character_id) == (
            second_result.states[character_id]
        )

    assert_two_events_persisted(store)


def test_replaying_first_event_does_not_cancel_later_event_effects(
    runtime,
    store,
):
    first_event, second_event = make_event_sequence()

    process_event(runtime, first_event)
    second_result = process_event(runtime, second_event)
    expected_states = second_result.states

    assert_mixed_event_state(expected_states)

    replayed_first = process_event(runtime, first_event)

    assert replayed_first.states == expected_states
    assert_mixed_event_state(replayed_first.states)

    for character_id in ("victim", "perpetrator", "witness"):
        assert store.get_character_state(character_id) == (
            expected_states[character_id]
        )

    assert_two_events_persisted(store)


def test_mixed_event_sequence_and_replay_survive_database_reopen(
    tmp_path,
):
    database_path = tmp_path / "mixed_event_recovery.db"
    first_event, second_event = make_event_sequence()

    first_store = SQLiteCharacterStateStore(database_path)

    try:
        first_runtime = make_runtime(first_store)

        process_event(first_runtime, first_event)
        second_result = process_event(first_runtime, second_event)

        expected_states = second_result.states

        assert_mixed_event_state(expected_states)
        assert_two_events_persisted(first_store)

    finally:
        first_store.close()

    second_store = SQLiteCharacterStateStore(database_path)

    try:
        restored_runtime = make_runtime(second_store)

        assert_two_events_persisted(second_store)

        for character_id in ("victim", "perpetrator", "witness"):
            assert second_store.get_character_state(character_id) == (
                expected_states[character_id]
            )

        # Retry the later event first, then the earlier event.
        # Neither retry may apply an effect twice or revert state.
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
        assert_mixed_event_state(replayed_first.states)

        assert_two_events_persisted(second_store)

        for character_id in ("victim", "perpetrator", "witness"):
            assert second_store.get_character_state(character_id) == (
                expected_states[character_id]
            )

    finally:
        second_store.close()
