
from dataclasses import FrozenInstanceError

import pytest

from vita_nps11.domain.character_state import CharacterState


def make_state(**overrides) -> CharacterState:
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


def test_create_character_state():
    state = make_state()

    assert state.character_id == "character-a"
    assert state.values["confidence"] == 0.7
    assert state.values["fear"] == 0.2
    assert state.relationships["character-b"]["trust"] == 0.8


def test_empty_state_is_valid():
    state = make_state(values={}, relationships={})

    assert state.values == {}
    assert state.relationships == {}


def test_state_values_are_normalized_to_float():
    state = make_state(
        values={
            "confidence": 1,
            "fear": 0,
        }
    )

    assert state.values["confidence"] == 1.0
    assert state.values["fear"] == 0.0
    assert isinstance(state.values["confidence"], float)


@pytest.mark.parametrize(
    "invalid_id",
    ["", " ", None, 123],
)
def test_rejects_invalid_character_id(invalid_id):
    with pytest.raises(ValueError):
        make_state(character_id=invalid_id)


@pytest.mark.parametrize(
    "invalid_key",
    ["", " ", None, 123],
)
def test_rejects_invalid_state_key(invalid_key):
    with pytest.raises(ValueError):
        make_state(values={invalid_key: 0.5})


@pytest.mark.parametrize(
    "value",
    [-0.0001, 1.0001],
)
def test_rejects_values_outside_normalized_range(value):
    with pytest.raises(ValueError):
        make_state(values={"confidence": value})


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_rejects_non_finite_values(value):
    with pytest.raises(ValueError):
        make_state(values={"confidence": value})


@pytest.mark.parametrize(
    "value",
    [True, False, "0.5", None],
)
def test_rejects_non_numeric_values(value):
    with pytest.raises(TypeError):
        make_state(values={"confidence": value})


@pytest.mark.parametrize(
    "value",
    [0.0, 1.0],
)
def test_accepts_normalized_boundary_values(value):
    state = make_state(values={"confidence": value})

    assert state.values["confidence"] == value


def test_values_must_be_a_mapping():
    with pytest.raises(TypeError):
        make_state(values=[("confidence", 0.5)])


def test_relationships_must_be_a_mapping():
    with pytest.raises(TypeError):
        make_state(relationships=[])


def test_relationship_values_must_be_a_mapping():
    with pytest.raises(TypeError):
        make_state(
            relationships={
                "character-b": 0.5,
            }
        )


def test_rejects_invalid_relationship_target():
    with pytest.raises(ValueError):
        make_state(
            relationships={
                " ": {"trust": 0.5},
            }
        )


def test_rejects_self_relationship():
    with pytest.raises(ValueError):
        make_state(
            relationships={
                "character-a": {"trust": 0.5},
            }
        )


def test_value_for_returns_existing_value():
    state = make_state()

    assert state.value_for("confidence") == 0.7


def test_value_for_returns_default_when_missing():
    state = make_state()

    assert state.value_for("anger") == 0.0
    assert state.value_for("anger", default=0.3) == 0.3


def test_value_for_rejects_invalid_default():
    state = make_state()

    with pytest.raises(ValueError):
        state.value_for("anger", default=1.5)


def test_relationship_value_for_returns_existing_value():
    state = make_state()

    assert (
        state.relationship_value_for(
            "character-b",
            "trust",
        )
        == 0.8
    )


def test_relationship_value_for_returns_default_when_missing():
    state = make_state()

    assert (
        state.relationship_value_for(
            "character-c",
            "trust",
        )
        == 0.0
    )

    assert (
        state.relationship_value_for(
            "character-c",
            "trust",
            default=0.6,
        )
        == 0.6
    )


def test_relationship_value_for_rejects_self_relationship():
    state = make_state()

    with pytest.raises(ValueError):
        state.relationship_value_for(
            "character-a",
            "trust",
        )


def test_state_is_immutable():
    state = make_state()

    with pytest.raises(FrozenInstanceError):
        state.character_id = "character-c"


def test_state_values_are_immutable():
    state = make_state()

    with pytest.raises(TypeError):
        state.values["confidence"] = 0.9


def test_relationship_values_are_immutable():
    state = make_state()

    with pytest.raises(TypeError):
        state.relationships["character-b"]["trust"] = 0.1


def test_to_record_returns_serialization_compatible_data():
    state = make_state()

    record = state.to_record()

    assert record == {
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


def test_from_record_restores_character_state():
    original = make_state()

    restored = CharacterState.from_record(
        original.to_record()
    )

    assert restored == original
    assert restored.character_id == original.character_id
    assert dict(restored.values) == dict(original.values)


def test_from_record_restores_relationships():
    original = make_state()

    restored = CharacterState.from_record(
        original.to_record()
    )

    assert (
        restored.relationship_value_for(
            "character-b",
            "trust",
        )
        == 0.8
    )


def test_from_record_rejects_non_dictionary():
    with pytest.raises(TypeError):
        CharacterState.from_record([])


def test_from_record_rejects_missing_required_field():
    record = make_state().to_record()
    del record["character_id"]

    with pytest.raises(KeyError):
        CharacterState.from_record(record)
