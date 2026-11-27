
import pytest

from vita_nps11.domain.character_state import CharacterState
from vita_nps11.storage.character_state_store import (
    SQLiteCharacterStateStore,
)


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


if __name__ == "__main__":
    pytest.main([__file__])
