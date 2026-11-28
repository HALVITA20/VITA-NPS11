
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
from vita_nps11.storage.sqlite_store import (
    DuplicateConsequenceError,
    DuplicateEventError,
    DuplicateTraceError,
)

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)


def make_event():
    return WorldEvent(
        event_id="EVT-CONFLICT-001",
        event_type="betrayal",
        occurred_at=NOW,
        description="A trusted companion betrayed the character.",
        participants=(
            EventParticipant("victim", ParticipantRole.VICTIM),
            EventParticipant("traitor", ParticipantRole.PERPETRATOR),
        ),
    )


def make_perception():
    return PerceptionRecord(
        trace_id="TRACE-CONFLICT-001",
        character_id="victim",
        event_id="EVT-CONFLICT-001",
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
        consequence_id="CONSEQ-CONFLICT-001",
        character_id="victim",
        source_trace_id="TRACE-CONFLICT-001",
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


def process_baseline(pipeline):
    return pipeline.process_experience(
        event=make_event(),
        perception=make_perception(),
        proposal=make_proposal(),
        initial_state=make_initial_state(),
        now=NOW + timedelta(minutes=5),
        context_tags=("betrayal", "trust"),
    )


def assert_baseline_is_intact(store, baseline_result):
    assert store.get_event("EVT-CONFLICT-001") == make_event()

    traces = store.traces_for_character("victim")
    assert len(traces) == 1
    assert traces[0].record == make_perception()

    consequences = store.consequences_for_character("victim")
    assert len(consequences) == 1
    assert consequences[0] == baseline_result.consequence

    assert (
        store.get_character_state("victim")
        == baseline_result.state
    )


def test_event_id_conflict_does_not_modify_existing_history():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)
        baseline_result = process_baseline(pipeline)

        conflicting_event = replace(
            make_event(),
            description="Different content with the same event ID.",
        )

        with pytest.raises(DuplicateEventError):
            pipeline.process_experience(
                event=conflicting_event,
                perception=make_perception(),
                proposal=make_proposal(),
                initial_state=make_initial_state(),
                now=NOW + timedelta(minutes=5),
                context_tags=("betrayal", "trust"),
            )

        assert len(store.all_events()) == 1
        assert_baseline_is_intact(store, baseline_result)

        assert store.verify_event_chain() is True
        assert store.verify_event_chronology() is True

    finally:
        store.close()


def test_trace_id_conflict_reveals_event_persisted_before_failure():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)
        baseline_result = process_baseline(pipeline)

        second_event = replace(
            make_event(),
            event_id="EVT-CONFLICT-002",
            occurred_at=NOW + timedelta(minutes=10),
            description="A second independent world event.",
        )

        conflicting_perception = replace(
            make_perception(),
            event_id=second_event.event_id,
            summary="Different perception reusing an existing trace ID.",
            observed_at=NOW + timedelta(minutes=11),
        )

        second_proposal = replace(
            make_proposal(),
            consequence_id="CONSEQ-CONFLICT-002",
            created_at=NOW + timedelta(minutes=13),
        )

        with pytest.raises(DuplicateTraceError):
            pipeline.process_experience(
                event=second_event,
                perception=conflicting_perception,
                proposal=second_proposal,
                initial_state=make_initial_state(),
                now=NOW + timedelta(minutes=15),
                context_tags=("betrayal",),
            )

        # The event was committed before memory-trace insertion failed.
        events = store.all_events()
        assert len(events) == 2
        assert events[0].event == make_event()
        assert events[1].event == second_event

        # The conflicting trace must not replace the original trace.
        traces = store.traces_for_character("victim")
        assert len(traces) == 1
        assert traces[0].record == make_perception()

        # No consequence or state transition was created by the failed run.
        consequences = store.consequences_for_character("victim")
        assert len(consequences) == 1
        assert consequences[0] == baseline_result.consequence

        assert (
            store.get_character_state("victim")
            == baseline_result.state
        )

        assert store.verify_event_chain() is True
        assert store.verify_event_chronology() is True

    finally:
        store.close()


def test_consequence_id_conflict_reveals_event_and_trace_persisted_before_failure():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)
        baseline_result = process_baseline(pipeline)

        second_event = replace(
            make_event(),
            event_id="EVT-CONFLICT-003",
            occurred_at=NOW + timedelta(minutes=10),
            description="A second event preceding a conflicting consequence.",
        )

        second_perception = replace(
            make_perception(),
            trace_id="TRACE-CONFLICT-003",
            event_id=second_event.event_id,
            summary="A new perception for the second event.",
            observed_at=NOW + timedelta(minutes=11),
        )

        conflicting_proposal = replace(
            make_proposal(),
            source_trace_id=second_perception.trace_id,
            description="Different consequence reusing an existing ID.",
            created_at=NOW + timedelta(minutes=13),
        )

        with pytest.raises(DuplicateConsequenceError):
            pipeline.process_experience(
                event=second_event,
                perception=second_perception,
                proposal=conflicting_proposal,
                initial_state=make_initial_state(),
                now=NOW + timedelta(minutes=15),
                context_tags=("betrayal",),
            )

        # Event and perception were committed before consequence insertion failed.
        events = store.all_events()
        assert len(events) == 2
        assert events[0].event == make_event()
        assert events[1].event == second_event

        traces = store.traces_for_character("victim")
        assert len(traces) == 2

        stored_trace_ids = {
            item.record.trace_id
            for item in traces
        }
        assert stored_trace_ids == {
            "TRACE-CONFLICT-001",
            "TRACE-CONFLICT-003",
        }

        # The original consequence must remain unchanged.
        consequences = store.consequences_for_character("victim")
        assert len(consequences) == 1
        assert consequences[0] == baseline_result.consequence

        # The failed run must not apply another character-state effect.
        assert (
            store.get_character_state("victim")
            == baseline_result.state
        )

        assert store.verify_event_chain() is True
        assert store.verify_event_chronology() is True

    finally:
        store.close()
