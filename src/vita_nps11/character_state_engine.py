
"""Coordinate consequence validation and character-state transitions.

This engine connects two independent operations:

1. Validate that a state effect originates from a persistent consequence.
2. Apply the validated effect to an immutable character state.

It does not:
- generate consequences or effects;
- resolve conflicts between multiple effects;
- persist the resulting character state;
- guarantee idempotent application across repeated calls.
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
    """Validate and apply consequence-driven character-state changes."""

    def __init__(
        self,
        effect_validator: ConsequenceEffectEngine,
    ) -> None:
        if not callable(
            getattr(effect_validator, "validate", None)
        ):
            raise TypeError(
                "effect_validator must provide a validate method"
            )

        self.effect_validator = effect_validator

    def apply(
        self,
        state: CharacterState,
        effect: CharacterStateEffect,
    ) -> CharacterState:
        """Validate an effect and apply it to a character state.

        The transition is performed only after provenance validation
        succeeds. If validation raises an exception, no new state
        is returned and the original state remains unchanged.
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

        return CharacterStateTransitionEngine.apply(
            state,
            validated_effect,
        )
