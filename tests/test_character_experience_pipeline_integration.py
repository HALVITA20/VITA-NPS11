
from datetime import datetime, timedelta, timezone

from vita_nps11.character_state_engine import (
    CharacterStateApplicationEngine,
)
from vita_nps11.consequence_effect_engine import (
    ConsequenceEffectEngine,
)
from vita_nps11.consequence_engine import (
    ConsequenceEngine,
    ConsequenceProposal,
)
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import (
    CharacterStateEffect,
    EffectOperation,
)
from vita_nps11.domain.events import (
    EventParticipant,
    ParticipantRole,
    WorldEvent,
)
from vita_nps11.domain.perception import (
    PerceptionRecord,
    PerceptionSource,
)
from vita_nps11.memory.engine import MemoryEngine
from vita_nps11.storage.character_state_store import (
    SQLiteCharacterStateStore,
)


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def test_character_experience_pipeline_survives_database_reopen(
    tmp_path,
):
    database_path = tmp_path / "experience_pipeline.sqlite3"

    initial_state = CharacterState(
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

    event = WorldEvent(
        event_id="EVT-PIPELINE-001",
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

    perception = PerceptionRecord(
        trace_id="TRACE-PIPELINE-001",
        character_id="victim",
        event_id="EVT-PIPELINE-001",
        source=PerceptionSource.DIRECT,
        summary="I experienced betrayal by someone I trusted.",
        observed_at=NOW + timedelta(minutes=1),
        salience=0.9,
        confidence=0.95,
        context_tags=("betrayal", "trust"),
        subject_character_id="traitor",
    )

    first_store = SQLiteCharacterStateStore(database_path)

    try:
        assert first_store.append_event(event) is True

        memory_engine = MemoryEngine(first_store)

        assert memory_engine.remember(perception) is True

        recalled = memory_engine.recall(
            "victim",
            now=NOW + timedelta(minutes=2),
            context_tags=("trust",),
        )

        assert len(recalled) == 1
        assert recalled[0].trace.trace_id == "TRACE-PIPELINE-001"

        consequence_engine = ConsequenceEngine(first_store)

        proposal = ConsequenceProposal(
            consequence_id="CONSEQ-PIPELINE-001",
            character_id="victim",
            source_trace_id="TRACE-PIPELINE-001",
            consequence_type="relationship_change",
            description="Trust toward the traitor has been damaged.",
            created_at=NOW + timedelta(minutes=3),
            strength=0.8,
            target_character_id="traitor",
        )

        assert consequence_engine.submit(proposal) is True

        consequences = first_store.consequences_for_character(
            "victim"
        )

        assert len(consequences) == 1

        consequence = consequences[0]

        assert consequence.source_event_id == "EVT-PIPELINE-001"
        assert consequence.source_trace_id == "TRACE-PIPELINE-001"

        effect = CharacterStateEffect(
            effect_id="EFFECT-PIPELINE-001",
            consequence_id=consequence.consequence_id,
            character_id="victim",
            state_key="trust",
            operation=EffectOperation.ADD,
            value=-0.5,
            created_at=NOW + timedelta(minutes=4),
            target_character_id="traitor",
        )

        application_engine = CharacterStateApplicationEngine(
            effect_validator=ConsequenceEffectEngine(first_store),
            state_store=first_store,
        )

        updated_state = application_engine.apply(
            initial_state,
            effect,
        )

        assert (
            updated_state.relationship_value_for(
                "traitor",
                "trust",
            )
            == 0.3
        )

        assert (
            first_store.get_character_state("victim")
            == updated_state
        )

        assert first_store.verify_event_chain() is True

    finally:
        first_store.close()

    second_store = SQLiteCharacterStateStore(database_path)

    try:
        restored_memory = MemoryEngine(second_store).recall(
            "victim",
            now=NOW + timedelta(minutes=5),
        )

        assert len(restored_memory) == 1
        assert (
            restored_memory[0].trace.trace_id
            == "TRACE-PIPELINE-001"
        )

        restored_consequences = (
            second_store.consequences_for_character("victim")
        )

        assert len(restored_consequences) == 1
        assert (
            restored_consequences[0].consequence_id
            == "CONSEQ-PIPELINE-001"
        )

        restored_state = second_store.get_character_state(
            "victim"
        )

        assert restored_state == updated_state

        retry_engine = CharacterStateApplicationEngine(
            effect_validator=ConsequenceEffectEngine(second_store),
            state_store=second_store,
        )

        retried_state = retry_engine.apply(
            initial_state,
            effect,
        )

        assert retried_state == updated_state

        assert (
            second_store.get_character_state("victim")
            == updated_state
        )

        assert (
            retried_state.relationship_value_for(
                "traitor",
                "trust",
            )
            == 0.3
        )

        assert second_store.verify_event_chain() is True

    finally:
        second_store.close()
