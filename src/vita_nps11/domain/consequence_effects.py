
"""Typed state effects produced by persistent character consequences.

A CharacterStateEffect describes a structured change to character state.
It is linked to a previously stored consequence and never inferred from
free-form description text inside this domain model.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from math import isfinite


class EffectOperation(str, Enum):
    """Supported operations for normalized character-state values."""

    ADD = "add"
    SET = "set"


@dataclass(frozen=True, slots=True)
class CharacterStateEffect:
    """A validated state change caused by a persistent consequence.

    Values use a normalized scale:
    - ADD accepts a signed delta in [-1.0, 1.0].
    - SET accepts an absolute value in [0.0, 1.0].

    A missing target_character_id means the effect applies to the
    character generally. A target identifies a relationship-specific
    effect, such as trust toward a particular character.

    This model records an effect. It does not apply the effect to a
    character state or resolve conflicts between effects.
    """

    effect_id: str
    consequence_id: str
    character_id: str
    state_key: str
    operation: EffectOperation
    value: float
    created_at: datetime
    target_character_id: str | None = None

    def __post_init__(self) -> None:
        required_fields = (
            "effect_id",
            "consequence_id",
            "character_id",
            "state_key",
        )

        for field_name in required_fields:
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"{field_name} must be a non-empty string"
                )

        if not isinstance(self.operation, EffectOperation):
            raise TypeError(
                "operation must be an EffectOperation"
            )

        if self.target_character_id is not None:
            if (
                not isinstance(self.target_character_id, str)
                or not self.target_character_id.strip()
            ):
                raise ValueError(
                    "target_character_id must be None "
                    "or a non-empty string"
                )

            if self.target_character_id == self.character_id:
                raise ValueError(
                    "a character cannot be its own relationship target"
                )

        if (
            not isinstance(self.created_at, datetime)
            or self.created_at.tzinfo is None
            or self.created_at.utcoffset() is None
        ):
            raise ValueError(
                "created_at must be a timezone-aware datetime"
            )

        if isinstance(self.value, bool) or not isinstance(
            self.value, (int, float)
        ):
            raise TypeError("value must be numeric")

        if not isfinite(self.value):
            raise ValueError("value must be finite")

        if self.operation is EffectOperation.ADD:
            if not -1.0 <= self.value <= 1.0:
                raise ValueError(
                    "ADD value must be within [-1, 1]"
                )

        elif self.operation is EffectOperation.SET:
            if not 0.0 <= self.value <= 1.0:
                raise ValueError(
                    "SET value must be within [0, 1]"
                )

    @property
    def is_relationship_effect(self) -> bool:
        """Whether the effect applies to a specific relationship."""

        return self.target_character_id is not None

    def to_record(self) -> dict:
        """Convert the effect into a storage-compatible dictionary."""

        return {
            "effect_id": self.effect_id,
            "consequence_id": self.consequence_id,
            "character_id": self.character_id,
            "state_key": self.state_key,
            "operation": self.operation.value,
            "value": self.value,
            "created_at": self.created_at.isoformat(),
            "target_character_id": self.target_character_id,
        }

    @classmethod
    def from_record(cls, data: dict) -> "CharacterStateEffect":
        """Restore an effect from a storage-compatible dictionary."""

        return cls(
            effect_id=data["effect_id"],
            consequence_id=data["consequence_id"],
            character_id=data["character_id"],
            state_key=data["state_key"],
            operation=EffectOperation(data["operation"]),
            value=data["value"],
            created_at=datetime.fromisoformat(data["created_at"]),
            target_character_id=data.get("target_character_id"),
        )
