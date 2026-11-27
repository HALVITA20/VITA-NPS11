"""Deterministic scenario definition for VITA-EXP-001."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from vita_nps11.domain.events import EventParticipant, ParticipantRole, WorldEvent
from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource

UTC = timezone.utc
EVENT_TIME = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
DECISION_TIME = EVENT_TIME + timedelta(days=30)


@dataclass(frozen=True, slots=True)
class Scenario:
    event: WorldEvent
    perceptions: tuple[PerceptionRecord, ...]
    decision_time: datetime
    decision_characters: tuple[str, ...]
    target_character_id: str


def build_betrayal_scenario() -> Scenario:
    """Create one objective betrayal and three perspective-bound traces.

    The perpetrator, victim and witness all retain their own account. Only the
    victim and witness make the later trust decision; the perpetrator's trace
    is retained as a third perspective, not treated as proof of remorse.
    """
    event = WorldEvent(
        event_id="EXP001-EVENT-BETRAYAL",
        event_type="betrayal",
        occurred_at=EVENT_TIME,
        description="During a retreat, A abandons B and takes the only escape route.",
        participants=(
            EventParticipant("character_a", ParticipantRole.PERPETRATOR),
            EventParticipant("character_b", ParticipantRole.VICTIM),
            EventParticipant("character_c", ParticipantRole.WITNESS),
        ),
    )
    perceptions = (
        PerceptionRecord(
            trace_id="EXP001-MEM-A", character_id="character_a",
            event_id=event.event_id, source=PerceptionSource.DIRECT,
            summary="I abandoned B during the retreat and escaped alone.",
            observed_at=EVENT_TIME, salience=0.9, confidence=0.95,
            context_tags=("betrayal", "retreat", "trust"),
            subject_character_id="character_b",
        ),
        PerceptionRecord(
            trace_id="EXP001-MEM-B", character_id="character_b",
            event_id=event.event_id, source=PerceptionSource.DIRECT,
            summary="A abandoned me during the retreat when I depended on A.",
            observed_at=EVENT_TIME, salience=0.9, confidence=0.95,
            context_tags=("betrayal", "retreat", "trust"),
            subject_character_id="character_a",
        ),
        PerceptionRecord(
            trace_id="EXP001-MEM-C", character_id="character_c",
            event_id=event.event_id, source=PerceptionSource.WITNESSED,
            summary="I saw A leave B behind during the retreat.",
            observed_at=EVENT_TIME, salience=0.9, confidence=0.95,
            context_tags=("betrayal", "retreat", "trust"),
            subject_character_id="character_a",
        ),
    )
    return Scenario(
        event=event,
        perceptions=perceptions,
        decision_time=DECISION_TIME,
        decision_characters=("character_b", "character_c"),
        target_character_id="character_a",
    )
