
"""Persistent consequences of character-specific experiences.

A ConsequenceRecord describes an effect that an experience had
on a character. It is separate from the memory of that experience.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import isfinite


@dataclass(frozen=True, slots=True)
class ConsequenceRecord:
    consequence_id: str
    character_id: str

    source_event_id: str
    source_trace_id: str

    consequence_type: str
    description: str
    created_at: datetime
    strength: float = 1.0

    target_character_id: str | None = None

    def __post_init__(self) -> None:
        required_fields = (
            "consequence_id",
            "character_id",
            "source_event_id",
            "source_trace_id",
            "consequence_type",
            "description",
        )

        for field_name in required_fields:
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"{field_name} must be a non-empty string"
                )

        if self.target_character_id is not None:
            if (
                not isinstance(self.target_character_id, str)
                or not self.target_character_id.strip()
            ):
                raise ValueError(
                    "target_character_id must be None or a non-empty string"
                )

        if not isinstance(self.created_at, datetime):
            raise TypeError("created_at must be a datetime")

        if (
            self.created_at.tzinfo is None
            or self.created_at.utcoffset() is None
        ):
            raise ValueError("created_at must be timezone-aware")

        if isinstance(self.strength, bool) or not isinstance(
            self.strength, (int, float)
        ):
            raise TypeError("strength must be numeric")

        if not isfinite(self.strength):
            raise ValueError("strength must be finite")

        if not 0.0 <= self.strength <= 1.0:
            raise ValueError("strength must be within [0, 1]")

    def to_record(self) -> dict:
        return {
            "consequence_id": self.consequence_id,
            "character_id": self.character_id,
            "source_event_id": self.source_event_id,
            "source_trace_id": self.source_trace_id,
            "consequence_type": self.consequence_type,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
            "strength": self.strength,
            "target_character_id": self.target_character_id,
        }

    @classmethod
    def from_record(cls, data: dict) -> "ConsequenceRecord":
        return cls(
            consequence_id=data["consequence_id"],
            character_id=data["character_id"],
            source_event_id=data["source_event_id"],
            source_trace_id=data["source_trace_id"],
            consequence_type=data["consequence_type"],
            description=data["description"],
            created_at=datetime.fromisoformat(data["created_at"]),
            strength=data["strength"],
            target_character_id=data.get("target_character_id"),
        )
