
from datetime import datetime, timezone

import pytest

from vita_nps11.character_state_engine import (
    CharacterStateApplicationEngine,
)
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.character_state_transition import (
    CharacterStateTransitionError,
)
from vita_nps11.domain.consequence_effects import (
    CharacterStateEffect,
    EffectOperation,
)


class FakeEffectValidator:
    def __init__(
        self,
        *,
        result=None,
        error=None,
    ):
        self.result = result
        self.error = error
        self.calls = []

    def validate(self, effect):
        self.calls.append(effect)

        if self.error is not None:
            raise self.error

        if self.result is not None:
            return self.result

        return effect


class FakeCharacterStateStore:
    def __init__(self, error=None):
        self.error = error
        self.saved_states = []

    def save_character_state(self, state):
        if self.error is not None:
            raise self.error

        self.saved_states.append(state)
        return True


def make_state() -> CharacterState:
    return CharacterState(
        character_id="character-a",
        values={
            "confidence": 0.5,
            "fear": 0.3,
        },
        relationships={
            "character-b": {
                "trust": 0.6,
            },
        },
    )


def make_effect(
    *,
    effect_id: str = "effect-001",
    character_id: str = "character-a",
    state_key: str = "confidence",
    operation: EffectOperation = EffectOperation.ADD,
    value: float = 0.2,
    target_character_id: str | None = None,
) -> CharacterStateEffect:
    return CharacterStateEffect(
        effect_id=effect_id,
        consequence_id="consequence-001",
        character_id=character_id,
        state_key=state_key,
        operation=operation,
        value=value,
        created_at=datetime.now(timezone.utc),
        target_character_id=target_character_id,
    )


def test_constructor_rejects_validator_without_validate_method():
    with pytest.raises(TypeError):
        CharacterStateApplicationEngine(object())


def test_constructor_accepts_validator_with_validate_method():
    validator = FakeEffectValidator()

    engine = CharacterStateApplicationEngine(validator)

    assert engine.effect_validator is validator
    assert engine.state_store is None


def test_constructor_accepts_optional_state_store():
    validator = FakeEffectValidator()
    store = FakeCharacterStateStore()

    engine = CharacterStateApplicationEngine(
        validator,
        state_store=store,
    )

    assert engine.effect_validator is validator
    assert engine.state_store is store


def test_constructor_rejects_store_without_save_method():
    with pytest.raises(
        TypeError,
        match="save_character_state",
    ):
        CharacterStateApplicationEngine(
            FakeEffectValidator(),
            state_store=object(),
        )


def test_apply_validates_effect_before_transition():
    state = make_state()
    effect = make_effect()
    validator = FakeEffectValidator()
    engine = CharacterStateApplicationEngine(validator)

    updated = engine.apply(state, effect)

    assert validator.calls == [effect]
    assert updated.values["confidence"] == pytest.approx(0.7)


def test_apply_returns_new_character_state():
    state = make_state()
    effect = make_effect()
    engine = CharacterStateApplicationEngine(
        FakeEffectValidator()
    )

    updated = engine.apply(state, effect)

    assert isinstance(updated, CharacterState)
    assert updated is not state


def test_apply_does_not_mutate_original_state():
    state = make_state()
    original_values = dict(state.values)
    effect = make_effect(value=0.3)

    engine = CharacterStateApplicationEngine(
        FakeEffectValidator()
    )

    updated = engine.apply(state, effect)

    assert dict(state.values) == original_values
    assert updated.values["confidence"] == pytest.approx(0.8)


def test_apply_propagates_validation_error_without_transition():
    state = make_state()
    effect = make_effect()
    validation_error = ValueError(
        "effect provenance rejected"
    )
    validator = FakeEffectValidator(error=validation_error)

    engine = CharacterStateApplicationEngine(validator)

    with pytest.raises(
        ValueError,
        match="effect provenance rejected",
    ):
        engine.apply(state, effect)

    assert validator.calls == [effect]
    assert state.values["confidence"] == 0.5


def test_apply_rejects_invalid_state_before_validation():
    effect = make_effect()
    validator = FakeEffectValidator()
    engine = CharacterStateApplicationEngine(validator)

    with pytest.raises(TypeError):
        engine.apply({}, effect)

    assert validator.calls == []


def test_apply_rejects_invalid_effect_before_validation():
    state = make_state()
    validator = FakeEffectValidator()
    engine = CharacterStateApplicationEngine(validator)

    with pytest.raises(TypeError):
        engine.apply(state, {})

    assert validator.calls == []


def test_apply_rejects_effect_for_another_character_after_validation():
    state = make_state()
    effect = make_effect(
        character_id="character-other"
    )
    validator = FakeEffectValidator()
    engine = CharacterStateApplicationEngine(validator)

    with pytest.raises(CharacterStateTransitionError):
        engine.apply(state, effect)

    assert validator.calls == [effect]
    assert state.values["confidence"] == 0.5


def test_apply_uses_effect_returned_by_validator():
    state = make_state()
    original_effect = make_effect(value=0.1)
    validated_effect = make_effect(
        effect_id="effect-validated",
        value=0.4,
    )
    validator = FakeEffectValidator(
        result=validated_effect
    )

    engine = CharacterStateApplicationEngine(validator)

    updated = engine.apply(state, original_effect)

    assert validator.calls == [original_effect]
    assert updated.values["confidence"] == pytest.approx(0.9)


def test_apply_supports_relationship_effects():
    state = make_state()
    effect = make_effect(
        state_key="trust",
        value=0.2,
        target_character_id="character-b",
    )
    engine = CharacterStateApplicationEngine(
        FakeEffectValidator()
    )

    updated = engine.apply(state, effect)

    assert (
        updated.relationship_value_for(
            "character-b",
            "trust",
        )
        == pytest.approx(0.8)
    )
    assert state.relationship_value_for(
        "character-b",
        "trust",
    ) == 0.6


def test_apply_preserves_character_identity():
    state = make_state()
    effect = make_effect()
    engine = CharacterStateApplicationEngine(
        FakeEffectValidator()
    )

    updated = engine.apply(state, effect)

    assert updated.character_id == "character-a"


def test_apply_persists_updated_state():
    state = make_state()
    effect = make_effect()
    validator = FakeEffectValidator()
    store = FakeCharacterStateStore()

    engine = CharacterStateApplicationEngine(
        validator,
        state_store=store,
    )

    updated = engine.apply(state, effect)

    assert validator.calls == [effect]
    assert len(store.saved_states) == 1
    assert store.saved_states[0] is updated
    assert store.saved_states[0].values["confidence"] == pytest.approx(
        0.7
    )


def test_apply_does_not_persist_when_validation_fails():
    state = make_state()
    effect = make_effect()
    validator = FakeEffectValidator(
        error=ValueError("validation failed")
    )
    store = FakeCharacterStateStore()

    engine = CharacterStateApplicationEngine(
        validator,
        state_store=store,
    )

    with pytest.raises(
        ValueError,
        match="validation failed",
    ):
        engine.apply(state, effect)

    assert store.saved_states == []


def test_apply_does_not_persist_when_transition_fails():
    state = make_state()
    effect = make_effect(
        character_id="character-other"
    )
    validator = FakeEffectValidator()
    store = FakeCharacterStateStore()

    engine = CharacterStateApplicationEngine(
        validator,
        state_store=store,
    )

    with pytest.raises(CharacterStateTransitionError):
        engine.apply(state, effect)

    assert store.saved_states == []


def test_apply_propagates_persistence_error():
    state = make_state()
    effect = make_effect()
    persistence_error = RuntimeError(
        "state persistence failed"
    )
    store = FakeCharacterStateStore(
        error=persistence_error
    )

    engine = CharacterStateApplicationEngine(
        FakeEffectValidator(),
        state_store=store,
    )

    with pytest.raises(
        RuntimeError,
        match="state persistence failed",
    ):
        engine.apply(state, effect)

    assert state.values["confidence"] == 0.5


def test_apply_without_store_preserves_existing_behavior():
    state = make_state()
    effect = make_effect()
    engine = CharacterStateApplicationEngine(
        FakeEffectValidator(),
        state_store=None,
    )

    updated = engine.apply(state, effect)

    assert updated.values["confidence"] == pytest.approx(0.7)
    assert updated.character_id == state.character_id
