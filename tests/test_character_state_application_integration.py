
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
