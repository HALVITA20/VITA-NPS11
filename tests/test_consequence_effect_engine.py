
from datetime import datetime, timedelta, timezone

import pytest

from vita_nps11.consequence_effect_engine import (
    ConsequenceEffectEngine,
    ConsequenceEffectRejectedError,
    UnknownConsequenceError,
)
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
from vita_nps11.storage.sqlite_store import SQLiteStore


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def store():
    database = SQLiteStore()

    event = WorldEvent(
        event_id="EVT-EFFECT",
        event_type="betrayal",
        occurred_at=NOW,
        description="A companion betrayed the character.",
        participants=(
            EventParticipant("victim", ParticipantRole.VICTIM),
            EventParticipant("traitor", ParticipantRole.PERPETRATOR),
        ),
    )
    database.append_event(event)

    trace = PerceptionRecord(
        trace_id="TRACE-EFFECT",
        character_id="victim",
        event_id="EVT-EFFECT",
        source=PerceptionSource.DIRECT,
        summary="The character personally experienced betrayal.",
        observed_at=NOW,
        salience=0.9,
        confidence=0.95,
        context_tags=("betrayal", "trust"),
        subject_character_id="traitor",
    )
    database.add_memory_trace(
        trace,
        role_weight=1.0,
        source_weight=1.0,
    )

    consequence = ConsequenceRecord(
        consequence_id="CONSEQ-EFFECT",
        character_id="victim",
        source_event_id="EVT-EFFECT",
        source_trace_id="TRACE-EFFECT",
        consequence_type="relationship_change",
        description="Trust toward the traitor has been damaged.",
        created_at=NOW + timedelta(minutes=1),
        strength=0.8,
        target_character_id="traitor",
    )
    database.add_consequence(consequence)

    yield database

    database.close()


def make_effect(**overrides) -> CharacterStateEffect:
    values = {
        "effect_id": "EFFECT-001",
        "consequence_id": "CONSEQ-EFFECT",
        "character_id": "victim",
        "state_key": "trust",
        "operation": EffectOperation.ADD,
        "value": -0.5,
        "created_at": NOW + timedelta(minutes=2),
        "target_character_id": "traitor",
    }
    values.update(overrides)
    return CharacterStateEffect(**values)


def test_valid_effect_is_accepted(store):
    engine = ConsequenceEffectEngine(store)
    effect = make_effect()

    result = engine.validate(effect)

    assert result is effect


def test_validation_does_not_modify_effect(store):
    engine = ConsequenceEffectEngine(store)
    effect = make_effect()

    original_record = effect.to_record()

    engine.validate(effect)

    assert effect.to_record() == original_record


def test_unknown_consequence_is_rejected(store):
    engine = ConsequenceEffectEngine(store)
    effect = make_effect(
        consequence_id="CONSEQ-UNKNOWN",
    )

    with pytest.raises(UnknownConsequenceError):
        engine.validate(effect)


def test_effect_with_wrong_relationship_target_is_rejected(store):
    engine = ConsequenceEffectEngine(store)
    effect = make_effect(
        target_character_id="someone-else",
    )

    with pytest.raises(ConsequenceEffectRejectedError):
        engine.validate(effect)


def test_general_effect_cannot_reference_relationship_consequence(store):
    engine = ConsequenceEffectEngine(store)
    effect = make_effect(
        target_character_id=None,
    )

    with pytest.raises(ConsequenceEffectRejectedError):
        engine.validate(effect)


def test_effect_cannot_predate_source_consequence(store):
    engine = ConsequenceEffectEngine(store)
    effect = make_effect(
        created_at=NOW,
    )

    with pytest.raises(ConsequenceEffectRejectedError):
        engine.validate(effect)


def test_effect_at_same_time_as_consequence_is_accepted(store):
    engine = ConsequenceEffectEngine(store)
    effect = make_effect(
        created_at=NOW + timedelta(minutes=1),
    )

    assert engine.validate(effect) is effect


def test_effect_for_unknown_character_is_rejected(store):
    engine = ConsequenceEffectEngine(store)
    effect = make_effect(
        character_id="unknown-character",
    )

    with pytest.raises(UnknownConsequenceError):
        engine.validate(effect)


def test_non_effect_object_is_rejected(store):
    engine = ConsequenceEffectEngine(store)

    with pytest.raises(TypeError):
        engine.validate("not-an-effect")


def test_character_mismatch_in_returned_consequence_is_rejected():
    consequence = ConsequenceRecord(
        consequence_id="CONSEQ-FOREIGN",
        character_id="another-character",
        source_event_id="EVT-OTHER",
        source_trace_id="TRACE-OTHER",
        consequence_type="trust_change",
        description="A consequence belonging to another character.",
        created_at=NOW,
        strength=0.8,
    )

    class ForeignConsequenceStore:
        def consequences_for_character(self, character_id):
            return (consequence,)

    engine = ConsequenceEffectEngine(
        ForeignConsequenceStore()
    )
    effect = make_effect(
        consequence_id="CONSEQ-FOREIGN",
    )

    with pytest.raises(ConsequenceEffectRejectedError):
        engine.validate(effect)
