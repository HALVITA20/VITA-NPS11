
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from vita_nps11.consequence_effects import (
    CharacterStateEffect,
    EffectOperation,
)


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def make_effect(**overrides) -> CharacterStateEffect:
    values = {
        "effect_id": "EFFECT-001",
        "consequence_id": "CONSEQ-001",
        "character_id": "character-a",
        "state_key": "trust",
        "operation": EffectOperation.ADD,
        "value": 0.25,
        "created_at": NOW,
    }
    values.update(overrides)
    return CharacterStateEffect(**values)


def test_create_add_effect():
    effect = make_effect()

    assert effect.effect_id == "EFFECT-001"
    assert effect.consequence_id == "CONSEQ-001"
    assert effect.character_id == "character-a"
    assert effect.state_key == "trust"
    assert effect.operation is EffectOperation.ADD
    assert effect.value == 0.25
    assert effect.created_at == NOW
    assert effect.target_character_id is None


def test_create_set_effect():
    effect = make_effect(
        operation=EffectOperation.SET,
        value=0.8,
    )

    assert effect.operation is EffectOperation.SET
    assert effect.value == 0.8


def test_add_accepts_negative_and_boundary_values():
    assert make_effect(value=-1.0).value == -1.0
    assert make_effect(value=1.0).value == 1.0
    assert make_effect(value=0.0).value == 0.0


def test_set_accepts_boundary_values():
    assert make_effect(
        operation=EffectOperation.SET,
        value=0.0,
    ).value == 0.0

    assert make_effect(
        operation=EffectOperation.SET,
        value=1.0,
    ).value == 1.0


@pytest.mark.parametrize(
    "field_name",
    [
        "effect_id",
        "consequence_id",
        "character_id",
        "state_key",
    ],
)
@pytest.mark.parametrize("invalid_value", ["", " ", None, 123])
def test_required_string_fields_are_validated(
    field_name,
    invalid_value,
):
    with pytest.raises(ValueError):
        make_effect(**{field_name: invalid_value})


@pytest.mark.parametrize(
    "value",
    [-1.0001, 1.0001],
)
def test_add_rejects_values_outside_normalized_range(value):
    with pytest.raises(ValueError):
        make_effect(value=value)


@pytest.mark.parametrize(
    "value",
    [-0.0001, 1.0001],
)
def test_set_rejects_values_outside_normalized_range(value):
    with pytest.raises(ValueError):
        make_effect(
            operation=EffectOperation.SET,
            value=value,
        )


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf")],
)
def test_rejects_non_finite_values(value):
    with pytest.raises(ValueError):
        make_effect(value=value)


@pytest.mark.parametrize(
    "value",
    [True, False, "0.5", None],
)
def test_rejects_non_numeric_values(value):
    with pytest.raises(TypeError):
        make_effect(value=value)


def test_integer_value_is_accepted():
    effect = make_effect(value=1)

    assert effect.value == 1


def test_rejects_invalid_operation_type():
    with pytest.raises(TypeError):
        make_effect(operation="add")


def test_relationship_effect_with_target():
    effect = make_effect(target_character_id="character-b")

    assert effect.target_character_id == "character-b"
    assert effect.is_relationship_effect is True


def test_general_effect_has_no_relationship_target():
    effect = make_effect()

    assert effect.target_character_id is None
    assert effect.is_relationship_effect is False


@pytest.mark.parametrize(
    "target",
    ["", " ", 123],
)
def test_rejects_invalid_relationship_target(target):
    with pytest.raises(ValueError):
        make_effect(target_character_id=target)


def test_rejects_self_relationship_target():
    with pytest.raises(ValueError):
        make_effect(target_character_id="character-a")


def test_created_at_must_be_timezone_aware():
    with pytest.raises(ValueError):
        make_effect(
            created_at=datetime(2026, 11, 28, 12, 0)
        )


@pytest.mark.parametrize(
    "created_at",
    [None, "2026-11-28T12:00:00+00:00", 123],
)
def test_rejects_non_datetime_created_at(created_at):
    with pytest.raises(ValueError):
        make_effect(created_at=created_at)


def test_effect_is_immutable():
    effect = make_effect()

    with pytest.raises(FrozenInstanceError):
        effect.value = 0.9


def test_to_record_returns_storage_compatible_data():
    effect = make_effect(
        target_character_id="character-b",
        operation=EffectOperation.SET,
        value=0.75,
    )

    record = effect.to_record()

    assert record == {
        "effect_id": "EFFECT-001",
        "consequence_id": "CONSEQ-001",
        "character_id": "character-a",
        "state_key": "trust",
        "operation": "set",
        "value": 0.75,
        "created_at": NOW.isoformat(),
        "target_character_id": "character-b",
    }


def test_from_record_restores_effect():
    original = make_effect(
        target_character_id="character-b",
        operation=EffectOperation.SET,
        value=0.75,
    )

    restored = CharacterStateEffect.from_record(
        original.to_record()
    )

    assert restored == original
    assert restored.operation is EffectOperation.SET
    assert restored.is_relationship_effect is True


def test_from_record_restores_general_effect():
    original = make_effect()

    restored = CharacterStateEffect.from_record(
        original.to_record()
    )

    assert restored == original
    assert restored.target_character_id is None


def test_from_record_rejects_unknown_operation():
    record = make_effect().to_record()
    record["operation"] = "multiply"

    with pytest.raises(ValueError):
        CharacterStateEffect.from_record(record)


def test_from_record_rejects_missing_required_field():
    record = make_effect().to_record()
    del record["character_id"]

    with pytest.raises(KeyError):
        CharacterStateEffect.from_record(record)
