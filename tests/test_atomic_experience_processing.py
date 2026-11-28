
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
    ConcurrentCharacterStateUpdateError,
    SQLiteCharacterStateStore,
)
from vita_nps11.storage.sqlite_store import (
    DuplicateConsequenceError,
    DuplicateTraceError,
)

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)


def make_event():
    return WorldEvent(
        event_id="ATOMIC-EVT-001",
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
        trace_id="ATOMIC-TRACE-001",
        character_id="victim",
        event_id="ATOMIC-EVT-001",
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
        consequence_id="ATOMIC-CONSEQ-001",
        character_id="victim",
        source_trace_id="ATOMIC-TRACE-001",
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


def make_second_event():
    return replace(
        make_event(),
        event_id="ATOMIC-EVT-002",
        occurred_at=NOW + timedelta(minutes=10),
        description="A second independent world event.",
    )


def make_second_perception(
    *,
    trace_id="ATOMIC-TRACE-002",
    event_id="ATOMIC-EVT-002",
):
    return replace(
        make_perception(),
        trace_id=trace_id,
        event_id=event_id,
        summary="A new perception of the second event.",
        observed_at=NOW + timedelta(minutes=11),
    )


def make_second_proposal(
    *,
    consequence_id="ATOMIC-CONSEQ-002",
    source_trace_id="ATOMIC-TRACE-002",
):
    return replace(
        make_proposal(),
        consequence_id=consequence_id,
        source_trace_id=source_trace_id,
        description="A new consequence of the second event.",
        created_at=NOW + timedelta(minutes=13),
    )


def assert_baseline_is_unchanged(store, baseline_result):
    events = store.all_events()
    assert len(events) == 1
    assert events[0].event == make_event()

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

    assert store.verify_event_chain() is True
    assert store.verify_event_chronology() is True


def test_trace_conflict_rolls_back_the_entire_experience():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)
        baseline_result = process_baseline(pipeline)

        second_event = make_second_event()

        # The second event deliberately reuses the first trace ID
        # with different content.
        conflicting_perception = make_second_perception(
            trace_id="ATOMIC-TRACE-001",
            event_id=second_event.event_id,
        )

        second_proposal = make_second_proposal(
            source_trace_id=conflicting_perception.trace_id,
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

        # Atomicity requirement:
        # the event inserted before the trace conflict must also roll back.
        assert_baseline_is_unchanged(store, baseline_result)

    finally:
        store.close()


def test_consequence_conflict_rolls_back_event_and_memory():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)
        baseline_result = process_baseline(pipeline)

        second_event = make_second_event()
        second_perception = make_second_perception()

        # The second proposal deliberately reuses the first consequence ID
        # with different content and a different source trace.
        conflicting_proposal = make_second_proposal(
            consequence_id="ATOMIC-CONSEQ-001",
            source_trace_id=second_perception.trace_id,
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

        # Atomicity requirement:
        # both the event and the new memory trace must roll back.
        assert_baseline_is_unchanged(store, baseline_result)

    finally:
        store.close()


def test_stale_character_state_rolls_back_all_prior_records():
    store = SQLiteCharacterStateStore()

    try:
        pipeline = make_pipeline(store)
        baseline_result = process_baseline(pipeline)

        second_event = make_second_event()
        second_perception = make_second_perception()
        second_proposal = make_second_proposal()

        # The baseline processing has already persisted an updated state.
        # Supplying the original initial state now deliberately creates
        # a stale snapshot at the final state-application stage.
        with pytest.raises(ConcurrentCharacterStateUpdateError):
            pipeline.process_experience(
                event=second_event,
                perception=second_perception,
                proposal=second_proposal,
                initial_state=make_initial_state(),
                now=NOW + timedelta(minutes=15),
                context_tags=("betrayal",),
            )

        # Atomicity requirement:
        # failure at state application must roll back the event,
        # memory trace, and consequence created earlier in the pipeline.
        assert_baseline_is_unchanged(store, baseline_result)

    finally:
        store.close()
