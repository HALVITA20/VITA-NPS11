
"""Persistent, structured state of an individual character.

CharacterState stores normalized character attributes and
relationship-specific values.

It is a domain model only. Applying consequence effects,
resolving conflicts, and persisting state belong to separate
components.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType
from typing import Mapping


def _validate_identifier(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"{field_name} must be a non-empty string"
        )


def _validate_state_value(value: float, field_name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{field_name} must be numeric")

    if not isfinite(value):
        raise ValueError(f"{field_name} must be finite")

    if not 0.0 <= value <= 1.0:
        raise ValueError(
            f"{field_name} must be within [0, 1]"
        )


@dataclass(frozen=True, slots=True)
class CharacterState:
    """Immutable snapshot of a character's normalized state.

    `values` contains character-wide attributes, for example:
    trustworthiness, confidence, fear, or stress.

    `relationships` maps another character ID to relationship
    attributes, for example trust or hostility toward that character.

    All stored values use the normalized [0.0, 1.0] scale.
    """

    character_id: str
    values: Mapping[str, float]
    relationships: Mapping[str, Mapping[str, float]]

    def __post_init__(self) -> None:
        _validate_identifier(self.character_id, "character_id")

        if not isinstance(self.values, Mapping):
            raise TypeError("values must be a mapping")

        if not isinstance(self.relationships, Mapping):
            raise TypeError("relationships must be a mapping")

        normalized_values: dict[str, float] = {}

        for state_key, value in self.values.items():
            _validate_identifier(state_key, "state_key")
            _validate_state_value(value, state_key)
            normalized_values[state_key] = float(value)

        normalized_relationships: dict[str, Mapping[str, float]] = {}

        for target_character_id, relationship_values in (
            self.relationships.items()
        ):
            _validate_identifier(
                target_character_id,
                "target_character_id",
            )

            if target_character_id == self.character_id:
                raise ValueError(
                    "a character cannot have a relationship with itself"
                )

            if not isinstance(relationship_values, Mapping):
                raise TypeError(
                    "each relationship state must be a mapping"
                )

            normalized_target_values: dict[str, float] = {}

            for state_key, value in relationship_values.items():
                _validate_identifier(state_key, "state_key")
                _validate_state_value(value, state_key)
                normalized_target_values[state_key] = float(value)

            normalized_relationships[target_character_id] = (
                MappingProxyType(normalized_target_values)
            )

        object.__setattr__(
            self,
            "values",
            MappingProxyType(normalized_values),
        )
        object.__setattr__(
            self,
            "relationships",
            MappingProxyType(normalized_relationships),
        )

    def value_for(
        self,
        state_key: str,
        default: float = 0.0,
    ) -> float:
        """Return a character-wide state value."""
        _validate_identifier(state_key, "state_key")
        _validate_state_value(default, "default")

        return self.values.get(state_key, float(default))

    def relationship_value_for(
        self,
        target_character_id: str,
        state_key: str,
        default: float = 0.0,
    ) -> float:
        """Return a state value toward a specific character."""
        _validate_identifier(
            target_character_id,
            "target_character_id",
        )
        _validate_identifier(state_key, "state_key")
        _validate_state_value(default, "default")

        if target_character_id == self.character_id:
            raise ValueError(
                "a character cannot query a relationship with itself"
            )

        target_values = self.relationships.get(
            target_character_id,
            {},
        )

        return target_values.get(state_key, float(default))

    def to_record(self) -> dict:
        """Convert the state into a serialization-compatible dictionary."""
        return {
            "character_id": self.character_id,
            "values": dict(self.values),
            "relationships": {
                target_character_id: dict(relationship_values)
                for target_character_id, relationship_values
                in self.relationships.items()
            },
        }

    @classmethod
    def from_record(cls, data: dict) -> "CharacterState":
        """Restore a character state from a serialized dictionary."""
        if not isinstance(data, dict):
            raise TypeError("data must be a dictionary")

        return cls(
            character_id=data["character_id"],
            values=data["values"],
            relationships=data["relationships"],
        )
