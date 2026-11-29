
from datetime import datetime, timedelta, timezone

import pytest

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
from vita_nps11.storage.consequence_effect_store import (
    DuplicateConsequenceEffectError,
    InvalidConsequenceEffectError,
    MissingConsequenceError,
    SQLiteEffectStore,
)


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def seed_store(store):
    event = WorldEvent(
        event_id="EVT-EFFECT-STORE",
        event_type="betrayal",
        occurred_at=NOW,
        description="A companion betrayed the character.",
        participants=(
            EventParticipant("victim", ParticipantRole.VICTIM),
            EventParticipant("traitor", ParticipantRole.PERPETRATOR),
        ),
    )
    store.append_event(event)

    trace = PerceptionRecord(
        trace_id="TRACE-EFFECT-STORE",
        character_id="victim",
        event_id="EVT-EFFECT-STORE",
        source=PerceptionSource.DIRECT,
        summary="The character personally experienced betrayal.",
        observed_at=NOW,
        salience=0.9,
        confidence=0.95,
        context_tags=("betrayal", "trust"),
        subject_character_id="traitor",
    )
    store.add_memory_trace(
        trace,
        role_weight=1.0,
        source_weight=1.0,
    )

    consequence = ConsequenceRecord(
        consequence_id="CONSEQ-EFFECT-STORE",
        character_id="victim",
        source_event_id="EVT-EFFECT-STORE",
        source_trace_id="TRACE-EFFECT-STORE",
        consequence_type="relationship_change",
        description="Trust toward the traitor has been damaged.",
        created_at=NOW + timedelta(minutes=1),
        strength=0.8,
        target_character_id="traitor",
    )
    store.add_consequence(consequence)

    return consequence


@pytest.fixture
def store():
    database = SQLiteEffectStore()
    seed_store(database)

    yield database

    database.close()


def make_effect(**overrides):
    values = {
        "effect_id": "EFFECT-001",
        "consequence_id": "CONSEQ-EFFECT-STORE",
        "character_id": "victim",
        "state_key": "trust",
        "operation": EffectOperation.ADD,
        "value": -0.5,
        "created_at": NOW + timedelta(minutes=2),
        "target_character_id": "traitor",
    }
    values.update(overrides)
    return CharacterStateEffect(**values)


def test_save_and_load_effect(store):
    effect = make_effect()

    saved = store.add_consequence_effect(effect)

    assert saved is True

    effects = store.consequence_effects_for_character("victim")

    assert len(effects) == 1
    assert effects[0] == effect


def test_identical_effect_is_idempotent(store):
    effect = make_effect()

    first_save = store.add_consequence_effect(effect)
    second_save = store.add_consequence_effect(effect)

    assert first_save is True
    assert second_save is False

    effects = store.consequence_effects_for_character("victim")
    assert len(effects) == 1


def test_conflicting_effect_id_is_rejected(store):
    effect = make_effect()
    store.add_consequence_effect(effect)

    conflicting = make_effect(value=-0.8)

    with pytest.raises(DuplicateConsequenceEffectError):
        store.add_consequence_effect(conflicting)


def test_unknown_consequence_is_rejected(store):
    effect = make_effect(
        consequence_id="CONSEQ-UNKNOWN",
    )

    with pytest.raises(MissingConsequenceError):
        store.add_consequence_effect(effect)


def test_effect_character_must_match_consequence(store):
    effect = make_effect(
        character_id="traitor",
        target_character_id=None,
    )

    with pytest.raises(InvalidConsequenceEffectError):
        store.add_consequence_effect(effect)


def test_effect_target_must_match_consequence(store):
    effect = make_effect(
        target_character_id="someone-else",
    )

    with pytest.raises(InvalidConsequenceEffectError):
        store.add_consequence_effect(effect)


def test_effect_cannot_predate_source_consequence(store):
    effect = make_effect(
        created_at=NOW,
    )

    with pytest.raises(InvalidConsequenceEffectError):
        store.add_consequence_effect(effect)


def test_effect_at_same_time_as_consequence_is_accepted(store):
    effect = make_effect(
        created_at=NOW + timedelta(minutes=1),
    )

    assert store.add_consequence_effect(effect) is True


def test_effects_are_ordered_chronologically(store):
    later = make_effect(
        effect_id="EFFECT-LATER",
        created_at=NOW + timedelta(minutes=4),
    )
    earlier = make_effect(
        effect_id="EFFECT-EARLIER",
        created_at=NOW + timedelta(minutes=2),
    )

    store.add_consequence_effect(later)
    store.add_consequence_effect(earlier)

    effects = store.consequence_effects_for_character("victim")

    assert [effect.effect_id for effect in effects] == [
        "EFFECT-EARLIER",
        "EFFECT-LATER",
    ]


def test_effects_can_be_filtered_by_state_key(store):
    trust_effect = make_effect(
        effect_id="EFFECT-TRUST",
        state_key="trust",
    )
    fear_effect = make_effect(
        effect_id="EFFECT-FEAR",
        state_key="fear",
    )

    store.add_consequence_effect(trust_effect)
    store.add_consequence_effect(fear_effect)

    effects = store.consequence_effects_for_character(
        "victim",
        state_key="trust",
    )

    assert len(effects) == 1
    assert effects[0] == trust_effect


def test_effects_can_be_filtered_by_target_character(store):
    effect = make_effect()
    store.add_consequence_effect(effect)

    matching = store.consequence_effects_for_character(
        "victim",
        target_character_id="traitor",
    )
    non_matching = store.consequence_effects_for_character(
        "victim",
        target_character_id="someone-else",
    )

    assert matching == (effect,)
    assert non_matching == ()


def test_effects_can_be_limited(store):
    first = make_effect(
        effect_id="EFFECT-001",
        created_at=NOW + timedelta(minutes=2),
    )
    second = make_effect(
        effect_id="EFFECT-002",
        created_at=NOW + timedelta(minutes=3),
    )

    store.add_consequence_effect(first)
    store.add_consequence_effect(second)

    effects = store.consequence_effects_for_character(
        "victim",
        limit=1,
    )

    assert len(effects) == 1
    assert effects[0] == first


def test_effects_are_isolated_by_character(store):
    effect = make_effect()
    store.add_consequence_effect(effect)

    victim_effects = store.consequence_effects_for_character("victim")
    traitor_effects = store.consequence_effects_for_character("traitor")

    assert victim_effects == (effect,)
    assert traitor_effects == ()


def test_effect_survives_database_reopen(tmp_path):
    database_path = tmp_path / "consequence_effects.db"

    first_store = SQLiteEffectStore(database_path)
    seed_store(first_store)

    effect = make_effect()
    first_store.add_consequence_effect(effect)
    first_store.close()

    second_store = SQLiteEffectStore(database_path)

    try:
        restored = second_store.consequence_effects_for_character(
            "victim"
        )

        assert len(restored) == 1
        assert restored[0] == effect
    finally:
        second_store.close()


def test_non_effect_object_is_rejected(store):
    with pytest.raises(TypeError):
        store.add_consequence_effect("not-an-effect")


def test_invalid_limit_is_rejected(store):
    with pytest.raises(ValueError):
        store.consequence_effects_for_character(
            "victim",
            limit=0,
        )

    with pytest.raises(TypeError):
        store.consequence_effects_for_character(
            "victim",
            limit=1.5,
        )


if __name__ == "__main__":
    pytest.main([__file__])


def test_add_effect_joins_existing_transaction_and_rolls_back_with_outer_scope(store):
    effect = make_effect()

    with pytest.raises(RuntimeError, match="abort outer transaction"):
        with store.transaction():
            assert store.add_consequence_effect(effect) is True
            raise RuntimeError("abort outer transaction")

    assert store.consequence_effects_for_character("victim") == ()


def test_add_effect_joins_existing_transaction_and_commits_with_outer_scope(store):
    effect = make_effect()

    with store.transaction():
        assert store.add_consequence_effect(effect) is True

    assert store.consequence_effects_for_character("victim") == (effect,)
