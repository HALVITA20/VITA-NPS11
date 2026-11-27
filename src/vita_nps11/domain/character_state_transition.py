
"""Apply one consequence effect to an immutable character state.

This module implements the state-transition operation only.

It does not:
- validate consequence provenance;
- resolve conflicts between multiple effects;
- persist the resulting state;
- track already-applied effect identifiers.

Those responsibilities belong to separate components.
"""

from __future__ import annotations

from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import (
    CharacterStateEffect,
    EffectOperation,
)


class CharacterStateTransitionError(ValueError):
    """Raised when an effect cannot be applied to a character state."""


class CharacterStateTransitionEngine:
    """Apply individual typed effects to immutable character states."""

    @staticmethod
    def apply(
        state: CharacterState,
        effect: CharacterStateEffect,
    ) -> CharacterState:
        """Return a new character state with one effect applied.

        ADD applies a signed delta and clamps the result to [0.0, 1.0].
        SET replaces the existing value with the supplied absolute value.

        Missing state attributes start at 0.0 for ADD.
        Relationship effects update only the specified target.
        """

        if not isinstance(state, CharacterState):
            raise TypeError("state must be a CharacterState")

        if not isinstance(effect, CharacterStateEffect):
            raise TypeError(
                "effect must be a CharacterStateEffect"
            )

        if state.character_id != effect.character_id:
            raise CharacterStateTransitionError(
                "effect character does not match the target state"
            )

        if effect.target_character_id is None:
            updated_values = dict(state.values)

            current_value = updated_values.get(
                effect.state_key,
                0.0,
            )

            updated_values[effect.state_key] = (
                CharacterStateTransitionEngine._calculate_value(
                    current_value,
                    effect,
                )
            )

            return CharacterState(
                character_id=state.character_id,
                values=updated_values,
                relationships=state.relationships,
            )

        updated_relationships = {
            target_id: dict(values)
            for target_id, values in state.relationships.items()
        }

        target_values = updated_relationships.get(
            effect.target_character_id,
            {},
        )

        current_value = target_values.get(
            effect.state_key,
            0.0,
        )

        target_values[effect.state_key] = (
            CharacterStateTransitionEngine._calculate_value(
                current_value,
                effect,
            )
        )

        updated_relationships[effect.target_character_id] = (
            target_values
        )

        return CharacterState(
            character_id=state.character_id,
            values=state.values,
            relationships=updated_relationships,
        )

    @staticmethod
    def _calculate_value(
        current_value: float,
        effect: CharacterStateEffect,
    ) -> float:
        """Calculate one normalized state value."""

        if effect.operation is EffectOperation.SET:
            return float(effect.value)

        if effect.operation is EffectOperation.ADD:
            return max(
                0.0,
                min(1.0, current_value + effect.value),
            )

        raise CharacterStateTransitionError(
            f"unsupported effect operation: {effect.operation}"
        )
