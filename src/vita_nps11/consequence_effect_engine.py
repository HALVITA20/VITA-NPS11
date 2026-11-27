
"""Validation of structured character-state effects.

The engine verifies that an effect is grounded in an existing
persistent consequence belonging to the same character.

It does not apply effects to character state and does not persist
effects. Those responsibilities belong to separate components.
"""

from __future__ import annotations

from vita_nps11.domain.consequence_effects import CharacterStateEffect
from vita_nps11.storage.sqlite_store import SQLiteStore


class UnknownConsequenceError(KeyError):
    """Raised when an effect references a missing consequence."""


class ConsequenceEffectRejectedError(ValueError):
    """Raised when an effect conflicts with its source consequence."""


class ConsequenceEffectEngine:
    """Validates structured effects against persistent consequences."""

    def __init__(self, store: SQLiteStore) -> None:
        self.store = store

    def validate(
        self,
        effect: CharacterStateEffect,
    ) -> CharacterStateEffect:
        """Validate provenance and return the unchanged effect.

        The referenced consequence must:
        - exist in persistent storage;
        - belong to the same character;
        - have the same relationship target;
        - not occur later than the effect.
        """

        if not isinstance(effect, CharacterStateEffect):
            raise TypeError(
                "effect must be a CharacterStateEffect"
            )

        consequences = self.store.consequences_for_character(
            effect.character_id
        )

        consequence = next(
            (
                item
                for item in consequences
                if item.consequence_id == effect.consequence_id
            ),
            None,
        )

        if consequence is None:
            raise UnknownConsequenceError(
                effect.consequence_id
            )

        if consequence.character_id != effect.character_id:
            raise ConsequenceEffectRejectedError(
                "effect character does not match its consequence"
            )

        if (
            consequence.target_character_id
            != effect.target_character_id
        ):
            raise ConsequenceEffectRejectedError(
                "effect relationship target does not match "
                "its source consequence"
            )

        if effect.created_at < consequence.created_at:
            raise ConsequenceEffectRejectedError(
                "an effect cannot predate its source consequence"
            )

        return effect
