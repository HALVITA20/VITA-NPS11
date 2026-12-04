"""Tests for read-only C3A trace inspection."""

from datetime import datetime, timedelta, timezone

import pytest

from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import (
    CharacterStateEffect,
    EffectOperation,
)
from vita_nps11.domain.consequences import ConsequenceRecord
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
from vita_nps11.trace_inspection import TraceInspector


NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def store():
    database = SQLiteCharacterStateStore()
    yield database
    database.close()


def create_causal_chain(store):
    """Persist one complete event-to-state-application chain."""

    event = WorldEvent(
        event_id="TRACE-EVENT-001",
        event_type="betrayal",
        occurred_at=NOW,
        description="A companion betrayed the character.",
        participants=(
            EventParticipant("victim", ParticipantRole.VICTIM),
            EventParticipant("traitor", ParticipantRole.PERPETRATOR),
        ),
    )
    store.append_event(event)

    perception = PerceptionRecord(
        trace_id="TRACE-PERCEPTION-001",
        character_id="victim",
        event_id=event.event_id,
        source=PerceptionSource.DIRECT,
        summary="The character witnessed the betrayal.",
        observed_at=NOW + timedelta(minutes=1),
        salience=0.9,
        confidence=0.95,
        context_tags=("betrayal",),
        subject_character_id="traitor",
    )
    store.add_memory_trace(
        perception,
        role_weight=1.0,
        source_weight=1.0,
    )

    consequence = ConsequenceRecord(
        consequence_id="TRACE-CONSEQUENCE-001",
        character_id="victim",
        source_event_id=event.event_id,
        source_trace_id=perception.trace_id,
        consequence_type="relationship_change",
        description="Trust in the traitor was damaged.",
        created_at=NOW + timedelta(minutes=2),
        strength=0.8,
        target_character_id="traitor",
    )
    store.add_consequence(consequence)

    effect = CharacterStateEffect(
        effect_id="TRACE-APPLICATION-001",
        consequence_id=consequence.consequence_id,
        character_id="victim",
        state_key="confidence",
        operation=EffectOperation.ADD,
        value=-0.2,
        created_at=NOW + timedelta(minutes=3),
    )

    previous_state = CharacterState(
        character_id="victim",
        values={"confidence": 0.8},
        relationships={"traitor": {"trust": 0.8}},
    )
    resulting_state = CharacterState(
        character_id="victim",
        values={"confidence": 0.6},
        relationships={"traitor": {"trust": 0.8}},
    )

    store.apply_effect_once(
        effect,
        expected_state=previous_state,
        updated_state=resulting_state,
        require_provenance=True,
    )

    return {
        "event": event,
        "perception": perception,
        "consequence": consequence,
        "effect": effect,
        "state": resulting_state,
    }


def test_inspect_by_event_returns_the_causal_chain(store):
    records = create_causal_chain(store)

    report = TraceInspector(store).inspect(
        event_id="TRACE-EVENT-001"
    )

    assert report.query_type == "event_id"
    assert report.query_id == "TRACE-EVENT-001"
    assert report.event == records["event"]

    assert len(report.perceptions) == 1
    assert report.perceptions[0].record == records["perception"]

    assert report.consequences == (records["consequence"],)
    assert report.effects == (records["effect"],)

    assert len(report.applications) == 1
    assert report.applications[0].application_id == (
        records["effect"].effect_id
    )

    assert report.application_checks == (
        ("TRACE-APPLICATION-001", True),
    )
    assert report.issues == ()
    assert report.complete is True


def test_inspect_by_trace_finds_nonparticipant_testimony(store):
    event = WorldEvent(
        event_id="TESTIMONY-EVENT-001",
        event_type="public_argument",
        occurred_at=NOW,
        description="Two characters argued in the market.",
        participants=(
            EventParticipant(
                "speaker-a",
                ParticipantRole.OTHER_PRESENT,
            ),
            EventParticipant(
                "speaker-b",
                ParticipantRole.OTHER_PRESENT,
            ),
        ),
    )
    store.append_event(event)

    testimony = PerceptionRecord(
        trace_id="TESTIMONY-TRACE-001",
        character_id="listener",
        event_id=event.event_id,
        source=PerceptionSource.TESTIMONY,
        summary="A merchant later described the argument.",
        observed_at=NOW + timedelta(minutes=5),
        salience=0.6,
        confidence=0.7,
    )
    store.add_memory_trace(
        testimony,
        role_weight=0.5,
        source_weight=0.6,
    )

    report = TraceInspector(store).inspect(
        trace_id="TESTIMONY-TRACE-001"
    )

    assert report.event == event
    assert len(report.perceptions) == 1
    assert report.perceptions[0].record == testimony
    assert report.perceptions[0].record.source is (
        PerceptionSource.TESTIMONY
    )
    assert report.issues == ()
    assert report.complete is True


def test_inspect_by_application_returns_effect_and_current_state(store):
    records = create_causal_chain(store)

    report = TraceInspector(store).inspect(
        application_id="TRACE-APPLICATION-001"
    )

    assert report.query_type == "application_id"
    assert report.query_id == "TRACE-APPLICATION-001"

    assert report.event == records["event"]
    assert len(report.perceptions) == 1
    assert report.perceptions[0].record == records["perception"]

    assert report.consequences == (records["consequence"],)
    assert report.effects == (records["effect"],)

    assert len(report.applications) == 1
    provenance = report.applications[0]

    assert provenance.application_id == "TRACE-APPLICATION-001"
    assert provenance.previous_state_fingerprint
    assert provenance.resulting_state_fingerprint

    assert report.current_states == (records["state"],)

    assert report.application_checks == (
        ("TRACE-APPLICATION-001", True),
    )
    assert report.issues == ()
    assert report.complete is True


def test_unknown_identifiers_return_diagnostic_issues(store):
    inspector = TraceInspector(store)

    event_report = inspector.inspect(
        event_id="UNKNOWN-EVENT"
    )
    trace_report = inspector.inspect(
        trace_id="UNKNOWN-TRACE"
    )
    application_report = inspector.inspect(
        application_id="UNKNOWN-APPLICATION"
    )

    assert "event_not_found" in event_report.issues
    assert event_report.complete is False

    assert "trace_not_found" in trace_report.issues
    assert trace_report.complete is False

    assert "application_not_found" in application_report.issues
    assert application_report.complete is False


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {
            "event_id": "EVENT-1",
            "trace_id": "TRACE-1",
        },
        {
            "event_id": "",
        },
        {
            "trace_id": " ",
        },
    ],
)
def test_inspect_rejects_invalid_query_arguments(store, arguments):
    with pytest.raises(ValueError):
        TraceInspector(store).inspect(**arguments)


def test_public_read_methods_return_persisted_records_without_mutation(
    store,
):
    records = create_causal_chain(store)

    event_count_before = store._connection.execute(
        "SELECT COUNT(*) FROM world_events"
    ).fetchone()[0]
    trace_count_before = store._connection.execute(
        "SELECT COUNT(*) FROM memory_traces"
    ).fetchone()[0]
    consequence_count_before = store._connection.execute(
        "SELECT COUNT(*) FROM consequences"
    ).fetchone()[0]
    effect_count_before = store._connection.execute(
        "SELECT COUNT(*) FROM applied_character_effects"
    ).fetchone()[0]

    stored_trace = store.get_memory_trace(
        "TRACE-PERCEPTION-001"
    )
    stored_effect = store.get_applied_effect(
        records["effect"].effect_id
    )

    assert stored_trace is not None
    assert stored_trace.record == records["perception"]
    assert stored_effect == records["effect"]

    assert store.get_memory_trace("MISSING-TRACE") is None
    assert store.get_applied_effect("MISSING-EFFECT") is None

    assert store._connection.execute(
        "SELECT COUNT(*) FROM world_events"
    ).fetchone()[0] == event_count_before

    assert store._connection.execute(
        "SELECT COUNT(*) FROM memory_traces"
    ).fetchone()[0] == trace_count_before

    assert store._connection.execute(
        "SELECT COUNT(*) FROM consequences"
    ).fetchone()[0] == consequence_count_before

    assert store._connection.execute(
        "SELECT COUNT(*) FROM applied_character_effects"
    ).fetchone()[0] == effect_count_before


@pytest.mark.parametrize(
    "invalid_id",
    ["", " ", None, 123],
)
def test_public_read_methods_reject_invalid_identifiers(
    store,
    invalid_id,
):
    with pytest.raises(ValueError):
        store.get_memory_trace(invalid_id)

    with pytest.raises(ValueError):
        store.get_applied_effect(invalid_id)
