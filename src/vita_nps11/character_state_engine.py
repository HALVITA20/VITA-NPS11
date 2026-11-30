
"""Coordinate consequence validation, state transitions, and persistence.

The application engine coordinates three operations:

1. Validate that a state effect originates from a persistent consequence.
2. Apply the validated effect to an immutable character state.
3. Persist the resulting state, using atomic effect application when
   the configured store supports it.

Stores implementing apply_effect_once provide effect-level idempotency
and atomic persistence of the effect record and resulting state.

Legacy stores implementing only save_character_state remain supported,
but do not provide effect-level idempotency.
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
    """Validate, apply, and persist character-state changes."""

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

        if state_store is not None:
            supports_atomic_application = callable(
                getattr(state_store, "apply_effect_once", None)
            )
            supports_snapshot_persistence = callable(
                getattr(state_store, "save_character_state", None)
            )

            if not (
                supports_atomic_application
                or supports_snapshot_persistence
            ):
                raise TypeError(
                    "state_store must provide an apply_effect_once "
                    "or save_character_state method"
                )

        self.effect_validator = effect_validator
        self.state_store = state_store

    def apply(
        self,
        state: CharacterState,
        effect: CharacterStateEffect,
        *,
        require_provenance: bool = False,
    ) -> CharacterState:
        """Validate, transition, and persist a character state.

        The original immutable state is never modified.

        When the store supports apply_effect_once, the validated effect,
        expected original state, and calculated updated state are passed
        to its atomic persistence operation.

        When only save_character_state is available, the resulting
        snapshot is persisted using the legacy behavior.

        Validation, transition, and persistence errors are propagated.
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

        if not isinstance(validated_effect, CharacterStateEffect):
            raise TypeError(
                "effect_validator must return a CharacterStateEffect"
            )

        updated_state = CharacterStateTransitionEngine.apply(
            state,
            validated_effect,
        )

        if self.state_store is None:
            return updated_state

        atomic_apply = getattr(
            self.state_store,
            "apply_effect_once",
            None,
        )

        if callable(atomic_apply):
            if require_provenance:
                persisted_state = atomic_apply(
                    validated_effect,
                    state,
                    updated_state,
                    require_provenance=True,
                )
            else:
                persisted_state = atomic_apply(
                    validated_effect,
                    state,
                    updated_state,
                )

            if not isinstance(persisted_state, CharacterState):
                raise TypeError(
                    "apply_effect_once must return a CharacterState"
                )

            return persisted_state

        self.state_store.save_character_state(
            updated_state
        )

        return updated_state
