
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
    """Return effects unchanged for persistence integration tests."""

    def validate(
        self,
        effect: CharacterStateEffect,
    ) -> CharacterStateEffect:
        return effect


def make_state(
    confidence: float = 0.7,
) -> CharacterState:
    return CharacterState(
        character_id="character-a",
        values={
            "confidence": confidence,
            "fear": 0.2,
            "stress": 0.4,
        },
        relationships={
            "character-b": {
                "trust": 0.8,
            }
        },
    )


def make_effect(
    *,
    effect_id: str = "effect-001",
    value: float = 0.1,
) -> CharacterStateEffect:
    return CharacterStateEffect(
        effect_id=effect_id,
        consequence_id=f"consequence-{effect_id}",
        character_id="character-a",
        state_key="confidence",
        operation=EffectOperation.ADD,
        value=value,
        created_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def store():
    database = SQLiteCharacterStateStore()
    yield database
    database.close()


@pytest.fixture
def engine(store):
    return CharacterStateApplicationEngine(
        effect_validator=PassthroughEffectValidator(),
        state_store=store,
    )


def test_engine_applies_effect_and_persists_result(
    store,
    engine,
):
    initial_state = make_state()
    effect = make_effect()

    result = engine.apply(initial_state, effect)
    persisted_state = store.get_character_state("character-a")

    assert result.values["confidence"] == pytest.approx(0.8)
    assert persisted_state == result
    assert persisted_state is not initial_state
    assert initial_state.values["confidence"] == pytest.approx(0.7)


def test_engine_does_not_apply_the_same_effect_twice(
    store,
    engine,
):
    initial_state = make_state()
    effect = make_effect()

    first_result = engine.apply(initial_state, effect)
    repeated_result = engine.apply(initial_state, effect)

    assert first_result.values["confidence"] == pytest.approx(0.8)
    assert repeated_result == first_result
    assert store.get_character_state("character-a") == first_result


def test_retry_of_old_effect_returns_latest_persisted_state(
    store,
    engine,
):
    initial_state = make_state()

    first_effect = make_effect(
        effect_id="effect-001",
        value=0.1,
    )
    second_effect = make_effect(
        effect_id="effect-002",
        value=0.1,
    )

    first_result = engine.apply(
        initial_state,
        first_effect,
    )

    second_result = engine.apply(
        first_result,
        second_effect,
    )

    retried_result = engine.apply(
        initial_state,
        first_effect,
    )

    assert first_result.values["confidence"] == pytest.approx(0.8)
    assert second_result.values["confidence"] == pytest.approx(0.9)

    # Retrying the first effect must not restore its older result.
    assert retried_result == second_result
    assert store.get_character_state("character-a") == second_result


def test_engine_rejects_reused_effect_id_with_different_content(
    store,
    engine,
):
    initial_state = make_state()

    original_effect = make_effect(
        effect_id="effect-001",
        value=0.1,
    )
    conflicting_effect = make_effect(
        effect_id="effect-001",
        value=0.3,
    )

    first_result = engine.apply(
        initial_state,
        original_effect,
    )

    with pytest.raises(DuplicateAppliedEffectError):
        engine.apply(
            initial_state,
            conflicting_effect,
        )

    assert store.get_character_state("character-a") == first_result
    assert first_result.values["confidence"] == pytest.approx(0.8)


def test_engine_rejects_new_effect_based_on_stale_state(
    store,
    engine,
):
    initial_state = make_state()

    first_effect = make_effect(
        effect_id="effect-001",
        value=0.1,
    )
    second_effect = make_effect(
        effect_id="effect-002",
        value=0.1,
    )

    current_state = engine.apply(
        initial_state,
        first_effect,
    )

    with pytest.raises(ConcurrentCharacterStateUpdateError):
        engine.apply(
            initial_state,
            second_effect,
        )

    # A rejected stale update must not overwrite the current snapshot.
    assert store.get_character_state("character-a") == current_state

    # The same new effect can be applied using the correct current state.
    updated_state = engine.apply(
        current_state,
        second_effect,
    )

    assert updated_state.values["confidence"] == pytest.approx(0.9)
    assert store.get_character_state("character-a") == updated_state


def test_engine_preserves_effect_idempotency_after_database_reopen(
    tmp_path,
):
    database_path = tmp_path / "character_application.db"

    initial_state = make_state()
    first_effect = make_effect(
        effect_id="effect-001",
        value=0.1,
    )

    first_store = SQLiteCharacterStateStore(database_path)

    try:
        first_engine = CharacterStateApplicationEngine(
            effect_validator=PassthroughEffectValidator(),
            state_store=first_store,
        )

        first_result = first_engine.apply(
            initial_state,
            first_effect,
        )

        assert first_result.values["confidence"] == pytest.approx(0.8)
    finally:
        first_store.close()

    second_store = SQLiteCharacterStateStore(database_path)

    try:
        second_engine = CharacterStateApplicationEngine(
            effect_validator=PassthroughEffectValidator(),
            state_store=second_store,
        )

        restored_state = second_store.get_character_state(
            "character-a"
        )

        assert restored_state == first_result

        retried_result = second_engine.apply(
            initial_state,
            first_effect,
        )

        assert retried_result == first_result
        assert second_store.get_character_state(
            "character-a"
        ) == first_result

        next_effect = make_effect(
            effect_id="effect-002",
            value=0.1,
        )

        next_result = second_engine.apply(
            restored_state,
            next_effect,
        )

        assert next_result.values["confidence"] == pytest.approx(0.9)
        assert second_store.get_character_state(
            "character-a"
        ) == next_result
    finally:
        second_store.close()
