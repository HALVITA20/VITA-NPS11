
from datetime import datetime, timezone

import pytest

from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.character_state_transition import (
    CharacterStateTransitionEngine,
    CharacterStateTransitionError,
)
from vita_nps11.domain.consequence_effects import (
    CharacterStateEffect,
    EffectOperation,
)


def make_state() -> CharacterState:
    return CharacterState(
        character_id="character-a",
        values={
            "confidence": 0.5,
            "fear": 0.3,
            "stress": 0.4,
        },
        relationships={
            "character-b": {
                "trust": 0.6,
                "hostility": 0.2,
            },
            "character-c": {
                "trust": 0.8,
            },
        },
    )


def make_effect(
    *,
    character_id: str = "character-a",
    state_key: str = "confidence",
    operation: EffectOperation = EffectOperation.ADD,
    value: float = 0.2,
    target_character_id: str | None = None,
) -> CharacterStateEffect:
    return CharacterStateEffect(
        effect_id="effect-001",
        consequence_id="consequence-001",
        character_id=character_id,
        state_key=state_key,
        operation=operation,
        value=value,
        created_at=datetime.now(timezone.utc),
        target_character_id=target_character_id,
    )


def test_add_increases_existing_state_value():
    state = make_state()
    effect = make_effect(value=0.2)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.values["confidence"] == pytest.approx(0.7)


def test_add_decreases_existing_state_value():
    state = make_state()
    effect = make_effect(value=-0.2)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.values["confidence"] == pytest.approx(0.3)


def test_add_clamps_result_to_upper_boundary():
    state = make_state()
    effect = make_effect(value=0.8)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.values["confidence"] == 1.0


def test_add_clamps_result_to_lower_boundary():
    state = make_state()
    effect = make_effect(value=-0.8)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.values["confidence"] == 0.0


def test_set_replaces_existing_state_value():
    state = make_state()
    effect = make_effect(
        operation=EffectOperation.SET,
        value=0.9,
    )

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.values["confidence"] == 0.9


def test_add_creates_missing_state_value_from_zero():
    state = make_state()
    effect = make_effect(
        state_key="anger",
        value=0.4,
    )

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.values["anger"] == 0.4


def test_set_creates_missing_state_value():
    state = make_state()
    effect = make_effect(
        state_key="anger",
        operation=EffectOperation.SET,
        value=0.7,
    )

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.values["anger"] == 0.7


def test_transition_preserves_unmodified_state_values():
    state = make_state()
    effect = make_effect(value=0.1)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.values["fear"] == 0.3
    assert updated.values["stress"] == 0.4


def test_transition_preserves_relationships_for_character_effect():
    state = make_state()
    effect = make_effect(value=0.1)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.relationships == state.relationships


def test_relationship_add_updates_only_target_relationship():
    state = make_state()
    effect = make_effect(
        state_key="trust",
        value=0.2,
        target_character_id="character-b",
    )

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert (
        updated.relationship_value_for(
            "character-b",
            "trust",
        )
        == pytest.approx(0.8)
    )

    assert (
        updated.relationship_value_for(
            "character-c",
            "trust",
        )
        == 0.8
    )


def test_relationship_set_replaces_target_value():
    state = make_state()
    effect = make_effect(
        state_key="trust",
        operation=EffectOperation.SET,
        value=0.1,
        target_character_id="character-b",
    )

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert (
        updated.relationship_value_for(
            "character-b",
            "trust",
        )
        == 0.1
    )


def test_relationship_effect_creates_missing_target():
    state = make_state()
    effect = make_effect(
        state_key="trust",
        value=0.5,
        target_character_id="character-d",
    )

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert (
        updated.relationship_value_for(
            "character-d",
            "trust",
        )
        == 0.5
    )


def test_relationship_effect_preserves_other_target_attributes():
    state = make_state()
    effect = make_effect(
        state_key="trust",
        value=0.1,
        target_character_id="character-b",
    )

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert (
        updated.relationship_value_for(
            "character-b",
            "hostility",
        )
        == 0.2
    )


def test_relationship_effect_preserves_character_wide_values():
    state = make_state()
    effect = make_effect(
        state_key="trust",
        value=0.1,
        target_character_id="character-b",
    )

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.values == state.values


def test_transition_does_not_mutate_original_state():
    state = make_state()
    original_confidence = state.values["confidence"]

    effect = make_effect(value=0.3)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert state.values["confidence"] == original_confidence
    assert updated.values["confidence"] == 0.8


def test_transition_returns_new_state_instance():
    state = make_state()
    effect = make_effect(value=0.1)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated is not state


def test_transition_preserves_character_identity():
    state = make_state()
    effect = make_effect(value=0.1)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert updated.character_id == state.character_id


def test_rejects_effect_for_another_character():
    state = make_state()
    effect = make_effect(
        character_id="character-other",
    )

    with pytest.raises(CharacterStateTransitionError):
        CharacterStateTransitionEngine.apply(
            state,
            effect,
        )


def test_rejects_invalid_state_argument():
    effect = make_effect()

    with pytest.raises(TypeError):
        CharacterStateTransitionEngine.apply(
            {},
            effect,
        )


def test_rejects_invalid_effect_argument():
    state = make_state()

    with pytest.raises(TypeError):
        CharacterStateTransitionEngine.apply(
            state,
            {},
        )


def test_result_remains_normalized_after_add():
    state = make_state()
    effect = make_effect(value=1.0)

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert all(
        0.0 <= value <= 1.0
        for value in updated.values.values()
    )


def test_relationship_result_remains_normalized_after_add():
    state = make_state()
    effect = make_effect(
        state_key="trust",
        value=1.0,
        target_character_id="character-b",
    )

    updated = CharacterStateTransitionEngine.apply(
        state,
        effect,
    )

    assert all(
        0.0 <= value <= 1.0
        for relationship in updated.relationships.values()
        for value in relationship.values()
    )
