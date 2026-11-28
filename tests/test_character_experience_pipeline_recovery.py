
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


class FailOnceResolver(ConsequenceEffectResolver):
    """Simulate a temporary failure during effect resolution."""

    def __init__(self):
        super().__init__(
            {
                "relationship_change": ConsequenceEffectRule(
                    consequence_type="relationship_change",
                    state_key="trust",
                    operation=EffectOperation.ADD,
                    value=-0.5,
                )
            }
        )
        self.has_failed = False

    def resolve(self, consequence):
        if not self.has_failed:
            self.has_failed = True
            raise RuntimeError("simulated temporary resolver failure")

        return super().resolve(consequence)


def make_event():
    return WorldEvent(
        event_id="EVT-RECOVERY-001",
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
        trace_id="TRACE-RECOVERY-001",
        character_id="victim",
        event_id="EVT-RECOVERY-001",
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
        consequence_id="CONSEQ-RECOVERY-001",
        character_id="victim",
        source_trace_id="TRACE-RECOVERY-001",
        consequence_type="relationship_change",
        description="Trust toward the traitor has been damaged.",
        created_at=NOW + timedelta(minutes=2),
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


def test_pipeline_resumes_after_effect_resolution_failure(
    tmp_path,
):
    store = SQLiteCharacterStateStore(
        tmp_path / "pipeline_recovery.sqlite3"
    )

    try:
        resolver = FailOnceResolver()
        pipeline = CharacterExperiencePipeline(
            store=store,
            effect_resolver=resolver,
        )

        arguments = {
            "event": make_event(),
            "perception": make_perception(),
            "proposal": make_proposal(),
            "initial_state": make_initial_state(),
            "now": NOW + timedelta(minutes=5),
            "context_tags": ("trust",),
            "recall_limit": 10,
        }

        # First attempt: event, memory, and consequence are persisted.
        # Effect resolution then fails.
        with pytest.raises(
            RuntimeError,
            match="simulated temporary resolver failure",
        ):
            pipeline.process_experience(**arguments)

        assert store.get_event("EVT-RECOVERY-001") is not None

        traces = store.traces_for_character("victim")
        assert len(traces) == 1
        assert traces[0].record.trace_id == "TRACE-RECOVERY-001"

        consequences = store.consequences_for_character("victim")
        assert len(consequences) == 1
        assert (
            consequences[0].consequence_id
            == "CONSEQ-RECOVERY-001"
        )

        # No state transition should have been committed yet.
        assert store.get_character_state("victim") is None

        # Second attempt: the same experience is submitted again.
        # Previously persisted stages must not create duplicates.
        result = pipeline.process_experience(**arguments)

        assert result.event_was_new is False
        assert result.memory_was_new is False
        assert result.consequence_was_new is False

        assert result.effect.effect_id == (
            "CONSEQ-RECOVERY-001:trust"
        )

        assert result.state.relationship_value_for(
            "traitor",
            "trust",
        ) == pytest.approx(0.4)

        assert store.get_character_state("victim") == result.state

        assert len(store.all_events()) == 1
        assert len(store.traces_for_character("victim")) == 1
        assert len(store.consequences_for_character("victim")) == 1

        assert store.verify_event_chain() is True

    finally:
        store.close()
