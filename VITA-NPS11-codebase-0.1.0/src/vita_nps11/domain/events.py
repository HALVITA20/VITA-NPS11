"""Immutable, objective world-event records.

A WorldEvent describes what happened in the simulated world.
It does not describe what every character knows or remembers.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum


class ParticipantRole(str, Enum):
    PERPETRATOR = "perpetrator"
    VICTIM = "victim"
    WITNESS = "witness"
    OTHER_PRESENT = "other_present"


@dataclass(frozen=True, slots=True)
class EventParticipant:
    character_id: str
    role: ParticipantRole

    def __post_init__(self) -> None:
        if not self.character_id or not self.character_id.strip():
            raise ValueError("character_id must not be empty")
        if not isinstance(self.role, ParticipantRole):
            raise TypeError("role must be a ParticipantRole")


@dataclass(frozen=True, slots=True)
class WorldEvent:
    event_id: str
    event_type: str
    occurred_at: datetime
    description: str
    participants: tuple[EventParticipant, ...] = ()

    def __post_init__(self) -> None:
        for field_name in ("event_id", "event_type", "description"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")

        if self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() is None:
            raise ValueError("occurred_at must be timezone-aware")

        ids = [p.character_id for p in self.participants]
        if len(ids) != len(set(ids)):
            raise ValueError("a character may have only one primary role per event")

    @property
    def occurred_at_utc(self) -> datetime:
        return self.occurred_at.astimezone(timezone.utc)

    def to_record(self) -> dict:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "occurred_at": self.occurred_at_utc.isoformat(),
            "description": self.description,
            "participants": [
                {"character_id": p.character_id, "role": p.role.value}
                for p in self.participants
            ],
        }

    @classmethod
    def from_record(cls, data: dict) -> "WorldEvent":
        return cls(
            event_id=data["event_id"],
            event_type=data["event_type"],
            occurred_at=datetime.fromisoformat(data["occurred_at"]),
            description=data["description"],
            participants=tuple(
                EventParticipant(
                    character_id=item["character_id"],
                    role=ParticipantRole(item["role"]),
                )
                for item in data["participants"]
            ),
        )

    def participant_role(self, character_id: str) -> ParticipantRole | None:
        for participant in self.participants:
            if participant.character_id == character_id:
                return participant.role
        return None
