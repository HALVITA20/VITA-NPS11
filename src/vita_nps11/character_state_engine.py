
"""Coordinate consequence validation, state transitions, and persistence.

The application engine coordinates three operations:

1. Validate that a state effect originates from a persistent consequence.
2. Apply the validated effect to an immutable character state.
3. Optionally persist the resulting state snapshot.

Persistence is optional to preserve compatibility with callers that
manage state storage independently.

This engine does not:
- generate consequences or effects;
- resolve conflicts between multiple effects;
- guarantee effect-level idempotency;
- provide an atomic transaction across consequence validation,
  state transition, and state persistence.
"""

from __future__ import annotations

from vita_nps11.consequence_effect_engine import (
    ConsequenceEffectEngine,
)
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.character_state_transition import (
    CharacterStateTransitionEngine,
)
from vita_nps11.domain.consequence_effects import CharacterStateEffect


class CharacterStateApplicationEngine:
    """Validate, apply, and optionally persist character-state changes."""

    def __init__(
        self,
        effect_validator: ConsequenceEffectEngine,
        state_store=None,
    ) -> None:
        if not callable(
            getattr(effect_validator, "validate", None)
        ):
            raise TypeError(
                "effect_validator must provide a validate method"
            )

        if state_store is not None and not callable(
            getattr(state_store, "save_character_state", None)
        ):
            raise TypeError(
                "state_store must provide a save_character_state method"
            )

        self.effect_validator = effect_validator
        self.state_store = state_store

    def apply(
        self,
        state: CharacterState,
        effect: CharacterStateEffect,
    ) -> CharacterState:
        """Validate an effect, apply it, and optionally persist the result.

        The original immutable state is never modified.

        If validation or transition fails, persistence is not attempted.
        If persistence fails, the exception is propagated and no updated
        state is returned to the caller.
        """
        if not isinstance(state, CharacterState):
            raise TypeError(
                "state must be a CharacterState"
            )

        if not isinstance(effect, CharacterStateEffect):
            raise TypeError(
                "effect must be a CharacterStateEffect"
            )

        validated_effect = self.effect_validator.validate(
            effect
        )

        updated_state = CharacterStateTransitionEngine.apply(
            state,
            validated_effect,
        )

        if self.state_store is not None:
            self.state_store.save_character_state(
                updated_state
            )

        return updated_state
