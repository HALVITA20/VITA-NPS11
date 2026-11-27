
from datetime import datetime, timezone

import pytest

from vita_nps11.character_state_engine import (
    CharacterStateApplicationEngine,
)
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import (
    CharacterStateEffect,
    EffectOperation,
)
from vita_nps11.storage.character_state_store import (
    ConcurrentCharacterStateUpdateError,
    DuplicateAppliedEffectError,
    SQLiteCharacterStateStore,
)


class PassthroughEffectValidator:
    """Test validator that returns an effect unchanged."""

    def validate(
        self,
        effect: CharacterStateEffect,
    ) -> CharacterStateEffect:
        return effect


def make_state(**overrides):
    values = {
        "character_id": "character-a",
        "values": {
            "confidence": 0.7,
            "fear": 0.2,
            "stress": 0.4,
        },
        "relationships": {
            "character-b": {
                "trust": 0.8,
                "hostility": 0.1,
            }
        },
    }
    values.update(overrides)
    return CharacterState(**values)


def make_effect(**overrides):
    values = {
        "effect_id": "effect-001",
        "consequence_id": "consequence-001",
        "character_id": "character-a",
        "state_key": "confidence",
        "operation": EffectOperation.ADD,
        "value": 0.1,
        "created_at": datetime.now(timezone.utc),
        "target_character_id": None,
    }
    values.update(overrides)
    return CharacterStateEffect(**values)


@pytest.fixture
def store():
    database = SQLiteCharacterStateStore()
    yield database
    database.close()


def test_save_and_load_character_state(store):
    state = make_state()

    saved = store.save_character_state(state)
    restored = store.get_character_state("character-a")

    assert saved is True
    assert restored == state
    assert isinstance(restored, CharacterState)


def test_identical_state_save_is_idempotent(store):
    state = make_state()

    first_save = store.save_character_state(state)
    second_save = store.save_character_state(state)

    assert first_save is True
    assert second_save is False

    restored = store.get_character_state("character-a")
    assert restored == state


def test_changed_state_updates_existing_snapshot(store):
    original = make_state()
    updated = make_state(
        values={
            "confidence": 0.9,
            "fear": 0.1,
            "stress": 0.2,
        }
    )

    assert store.save_character_state(original) is True
    assert store.save_character_state(updated) is True

    restored = store.get_character_state("character-a")

    assert restored == updated
    assert restored.values["confidence"] == 0.9


def test_states_are_isolated_by_character(store):
    first = make_state()

    second = make_state(
        character_id="character-c",
        values={"confidence": 0.3},
        relationships={},
    )

    store.save_character_state(first)
    store.save_character_state(second)

    assert store.get_character_state("character-a") == first
    assert store.get_character_state("character-c") == second


def test_missing_character_state_returns_none(store):
    assert store.get_character_state("unknown-character") is None


def test_relationships_are_restored(store):
    state = make_state()

    store.save_character_state(state)
    restored = store.get_character_state("character-a")

    assert restored is not None
    assert (
        restored.relationship_value_for(
            "character-b",
            "trust",
        )
        == 0.8
    )
    assert (
        restored.relationship_value_for(
            "character-b",
            "hostility",
        )
        == 0.1
    )


def test_state_survives_database_reopen(tmp_path):
    database_path = tmp_path / "character_states.db"

    first_store = SQLiteCharacterStateStore(database_path)
    state = make_state()
    first_store.save_character_state(state)
    first_store.close()

    second_store = SQLiteCharacterStateStore(database_path)

    try:
        restored = second_store.get_character_state("character-a")

        assert restored == state
        assert restored.relationships == state.relationships
    finally:
        second_store.close()


def test_non_character_state_object_is_rejected(store):
    with pytest.raises(TypeError):
        store.save_character_state("not-a-character-state")


@pytest.mark.parametrize(
    "invalid_character_id",
    ["", " ", None, 123],
)
def test_invalid_character_id_is_rejected(
    store,
    invalid_character_id,
):
    with pytest.raises(ValueError):
        store.get_character_state(invalid_character_id)


def test_application_engine_persists_updated_state_to_sqlite(store):
    initial_state = make_state()
    effect = make_effect()

    engine = CharacterStateApplicationEngine(
        effect_validator=PassthroughEffectValidator(),
        state_store=store,
    )

    updated_state = engine.apply(
        initial_state,
        effect,
    )

    restored_state = store.get_character_state("character-a")

    assert updated_state.values["confidence"] == pytest.approx(0.8)
    assert restored_state == updated_state
    assert restored_state is not initial_state
    assert initial_state.values["confidence"] == 0.7


def test_application_engine_persists_relationship_updates_to_sqlite(store):
    initial_state = make_state()
    effect = make_effect(
        state_key="trust",
        value=0.1,
        target_character_id="character-b",
    )

    engine = CharacterStateApplicationEngine(
        effect_validator=PassthroughEffectValidator(),
        state_store=store,
    )

    updated_state = engine.apply(
        initial_state,
        effect,
    )

    restored_state = store.get_character_state("character-a")

    assert restored_state == updated_state
    assert (
        restored_state.relationship_value_for(
            "character-b",
            "trust",
        )
        == pytest.approx(0.9)
    )
    assert (
        initial_state.relationship_value_for(
            "character-b",
            "trust",
        )
        == 0.8
    )


def test_apply_effect_once_persists_state_and_effect_atomically(store):
    initial_state = make_state()
    effect = make_effect()

    updated_state = make_state(
        values={
            "confidence": 0.8,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    result = store.apply_effect_once(
        effect,
        initial_state,
        updated_state,
    )

    assert result == updated_state
    assert store.get_character_state("character-a") == updated_state


def test_apply_effect_once_does_not_apply_identical_effect_twice(store):
    initial_state = make_state()
    effect = make_effect()

    first_updated_state = make_state(
        values={
            "confidence": 0.8,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    second_updated_state = make_state(
        values={
            "confidence": 0.9,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    first_result = store.apply_effect_once(
        effect,
        initial_state,
        first_updated_state,
    )

    repeated_result = store.apply_effect_once(
        effect,
        initial_state,
        second_updated_state,
    )

    assert first_result == first_updated_state

    # A retry returns the currently persisted state.
    # It must not overwrite it with another calculated result.
    assert repeated_result == first_updated_state
    assert store.get_character_state("character-a") == first_updated_state


def test_apply_effect_once_rejects_reused_id_with_different_content(store):
    initial_state = make_state()
    effect = make_effect()

    updated_state = make_state(
        values={
            "confidence": 0.8,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    store.apply_effect_once(
        effect,
        initial_state,
        updated_state,
    )

    conflicting_effect = make_effect(value=0.3)

    with pytest.raises(DuplicateAppliedEffectError):
        store.apply_effect_once(
            conflicting_effect,
            initial_state,
            updated_state,
        )

    assert store.get_character_state("character-a") == updated_state


def test_apply_effect_once_rejects_stale_expected_state(store):
    initial_state = make_state()
    store.save_character_state(initial_state)

    stale_state = make_state(
        values={
            "confidence": 0.6,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    effect = make_effect()

    updated_state = make_state(
        values={
            "confidence": 0.9,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    with pytest.raises(ConcurrentCharacterStateUpdateError):
        store.apply_effect_once(
            effect,
            stale_state,
            updated_state,
        )

    # A failed transaction must not modify the stored state.
    assert store.get_character_state("character-a") == initial_state

    # The same effect ID remains available after the failed transaction.
    valid_updated_state = make_state(
        values={
            "confidence": 0.8,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    result = store.apply_effect_once(
        effect,
        initial_state,
        valid_updated_state,
    )

    assert result == valid_updated_state


def test_apply_effect_once_rejects_states_from_different_characters(store):
    effect = make_effect()

    initial_state = make_state()

    updated_state = make_state(
        character_id="character-other",
        values={"confidence": 0.8},
        relationships={},
    )

    with pytest.raises(ValueError):
        store.apply_effect_once(
            effect,
            initial_state,
            updated_state,
        )


def test_apply_effect_once_rejects_invalid_effect(store):
    state = make_state()

    with pytest.raises(TypeError):
        store.apply_effect_once(
            "not-an-effect",
            state,
            state,
        )


def test_apply_effect_once_rejects_invalid_expected_state(store):
    effect = make_effect()
    state = make_state()

    with pytest.raises(TypeError):
        store.apply_effect_once(
            effect,
            "not-a-state",
            state,
        )


def test_apply_effect_once_rejects_invalid_updated_state(store):
    effect = make_effect()
    state = make_state()

    with pytest.raises(TypeError):
        store.apply_effect_once(
            effect,
            state,
            "not-a-state",
        )


def test_applied_effect_survives_database_reopen(tmp_path):
    database_path = tmp_path / "applied_effects.db"

    initial_state = make_state()
    effect = make_effect()

    updated_state = make_state(
        values={
            "confidence": 0.8,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    first_store = SQLiteCharacterStateStore(database_path)

    try:
        first_store.apply_effect_once(
            effect,
            initial_state,
            updated_state,
        )
    finally:
        first_store.close()

    second_store = SQLiteCharacterStateStore(database_path)

    try:
        repeated_result = second_store.apply_effect_once(
            effect,
            initial_state,
            make_state(
                values={
                    "confidence": 0.9,
                    "fear": 0.2,
                    "stress": 0.4,
                }
            ),
        )

        assert repeated_result == updated_state
        assert second_store.get_character_state("character-a") == updated_state
    finally:
        second_store.close()


def test_retry_of_old_effect_returns_latest_state_without_reapplying(store):
    initial_state = make_state()
    first_effect = make_effect(effect_id="effect-001")

    first_updated_state = make_state(
        values={
            "confidence": 0.8,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    store.apply_effect_once(
        first_effect,
        initial_state,
        first_updated_state,
    )

    second_effect = make_effect(
        effect_id="effect-002",
        value=0.1,
    )

    second_updated_state = make_state(
        values={
            "confidence": 0.9,
            "fear": 0.2,
            "stress": 0.4,
        }
    )

    store.apply_effect_once(
        second_effect,
        first_updated_state,
        second_updated_state,
    )

    retry_result = store.apply_effect_once(
        first_effect,
        initial_state,
        first_updated_state,
    )

    assert retry_result == second_updated_state
    assert store.get_character_state("character-a") == second_updated_state


if __name__ == "__main__":
    pytest.main([__file__])
