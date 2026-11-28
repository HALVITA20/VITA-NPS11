
"""Runtime for processing one world event across its participants.

The runtime creates role-specific perceptions and consequence proposals,
then delegates the complete lifecycle to CharacterExperiencePipeline.

Stable identifiers and event-derived timestamps make retries deterministic.
Character state is restored from the shared SQLite store when available.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime

from vita_nps11.character_experience_pipeline import (
    CharacterExperiencePipeline,
    CharacterExperienceResult,
)
from vita_nps11.consequence_engine import ConsequenceProposal
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.events import (
    ParticipantRole,
    WorldEvent,
)
from vita_nps11.domain.perception import PerceptionRecord
from vita_nps11.event_interpretation_policy import (
    AmbiguousInterpretationTargetError,
    EventInterpretationPolicy,
    EventInterpretationRule,
)


class EventRuntimeConfigurationError(ValueError):
    """Raised when runtime dependencies are inconsistent."""


@dataclass(frozen=True, slots=True)
class CharacterEventResult:
    """Result of processing one participant's experience."""

    character_id: str
    role: ParticipantRole
    experience: CharacterExperienceResult


@dataclass(frozen=True, slots=True)
class EventRuntimeResult:
    """Result of processing a world event for all participants."""

    event_id: str
    character_results: tuple[CharacterEventResult, ...]

    @property
    def states(self) -> dict[str, CharacterState]:
        """Return resulting states indexed by character ID."""

        return {
            item.character_id: item.experience.state
            for item in self.character_results
        }


class EventToStateRuntime:
    """Convert objective world events into individual character experiences."""

    def __init__(
        self,
        *,
        pipeline: CharacterExperiencePipeline,
        state_store,
        policy: EventInterpretationPolicy,
        initial_state_factory=None,
    ) -> None:
        if not callable(
            getattr(pipeline, "process_experience", None)
        ):
            raise TypeError(
                "pipeline must provide process_experience"
            )

        if not callable(
            getattr(state_store, "get_character_state", None)
        ):
            raise TypeError(
                "state_store must provide get_character_state"
            )

        if not isinstance(policy, EventInterpretationPolicy):
            raise TypeError(
                "policy must be an EventInterpretationPolicy"
            )

        pipeline_store = getattr(pipeline, "store", None)
        if pipeline_store is not state_store:
            raise EventRuntimeConfigurationError(
                "pipeline and runtime must use the same state store"
            )

        if initial_state_factory is not None and not callable(
            initial_state_factory
        ):
            raise TypeError(
                "initial_state_factory must be callable or None"
            )

        self.pipeline = pipeline
        self.state_store = state_store
        self.policy = policy
        self.initial_state_factory = (
            initial_state_factory or self._empty_initial_state
        )

    @staticmethod
    def _empty_initial_state(character_id: str) -> CharacterState:
        """Create an explicit empty state for a previously unseen character."""

        return CharacterState(
            character_id=character_id,
            values={},
            relationships={},
        )

    @staticmethod
    def _stable_id(
        prefix: str,
        event_id: str,
        character_id: str,
    ) -> str:
        """Create a stable identifier for an event-character pair."""

        material = f"{event_id}\0{character_id}".encode("utf-8")
        digest = hashlib.sha256(material).hexdigest()
        return f"{prefix}-{digest}"

    @staticmethod
    def _resolve_target(
        event: WorldEvent,
        rule: EventInterpretationRule,
    ) -> str | None:
        """Resolve a target role to exactly one participant."""

        if rule.target_role is None:
            return None

        matches = tuple(
            participant.character_id
            for participant in event.participants
            if participant.role is rule.target_role
        )

        if len(matches) != 1:
            raise AmbiguousInterpretationTargetError(
                f"rule for {event.event_type!r}/{rule.role.value!r} "
                f"requires exactly one {rule.target_role.value!r} "
                f"participant; found {len(matches)}"
            )

        return matches[0]

    def _prepare_experience(
        self,
        event: WorldEvent,
        character_id: str,
        role: ParticipantRole,
        rule: EventInterpretationRule,
        target_character_id: str | None,
    ) -> tuple[PerceptionRecord, ConsequenceProposal]:
        """Create deterministic perception and consequence input records."""

        trace_id = self._stable_id(
            "trace",
            event.event_id,
            character_id,
        )
        consequence_id = self._stable_id(
            "consequence",
            event.event_id,
            character_id,
        )

        perception = PerceptionRecord(
            trace_id=trace_id,
            character_id=character_id,
            event_id=event.event_id,
            source=rule.perception_source,
            summary=rule.perception_summary,
            observed_at=event.occurred_at,
            salience=rule.salience,
            confidence=rule.confidence,
            context_tags=rule.context_tags,
            subject_character_id=target_character_id,
        )

        proposal = ConsequenceProposal(
            consequence_id=consequence_id,
            character_id=character_id,
            source_trace_id=trace_id,
            consequence_type=rule.consequence_type,
            description=rule.consequence_description,
            created_at=event.occurred_at,
            strength=rule.strength,
            target_character_id=target_character_id,
        )

        return perception, proposal

    def process_event(
        self,
        event: WorldEvent,
        *,
        now: datetime,
        context_tags: tuple[str, ...] = (),
        recall_limit: int = 10,
    ) -> EventRuntimeResult:
        """Process one event for every participant.

        All policies and relationship targets are resolved before the
        first write. This prevents a missing rule or ambiguous target
        from leaving a partially processed event.

        Persistence remains stage-based: the complete multi-character
        operation is not one database transaction. Identical retries
        reuse stable event, trace, consequence, and effect identifiers.
        """

        if not isinstance(event, WorldEvent):
            raise TypeError("event must be a WorldEvent")

        if not isinstance(now, datetime):
            raise TypeError("now must be a datetime")

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware")

        if not isinstance(context_tags, tuple):
            raise TypeError("context_tags must be a tuple")

        if isinstance(recall_limit, bool) or not isinstance(
            recall_limit, int
        ):
            raise TypeError("recall_limit must be an integer")

        if recall_limit < 1:
            raise ValueError("recall_limit must be at least 1")

        if not event.participants:
            raise ValueError(
                "event must contain at least one participant"
            )

        # Resolve every rule and target before persisting anything.
        prepared = []

        for participant in event.participants:
            rule = self.policy.resolve(
                event.event_type,
                participant.role,
            )
            target_character_id = self._resolve_target(event, rule)

            perception, proposal = self._prepare_experience(
                event,
                participant.character_id,
                participant.role,
                rule,
                target_character_id,
            )

            prepared.append(
                (
                    participant.character_id,
                    participant.role,
                    perception,
                    proposal,
                )
            )

        results: list[CharacterEventResult] = []

        for character_id, role, perception, proposal in prepared:
            initial_state = self.state_store.get_character_state(
                character_id
            )

            if initial_state is None:
                initial_state = self.initial_state_factory(
                    character_id
                )

            if not isinstance(initial_state, CharacterState):
                raise TypeError(
                    "initial_state_factory must return a CharacterState"
                )

            if initial_state.character_id != character_id:
                raise ValueError(
                    "initial state factory returned a state "
                    "for a different character"
                )

            experience = self.pipeline.process_experience(
                event=event,
                perception=perception,
                proposal=proposal,
                initial_state=initial_state,
                now=now,
                context_tags=perception.context_tags,
                recall_limit=recall_limit,
            )

            results.append(
                CharacterEventResult(
                    character_id=character_id,
                    role=role,
                    experience=experience,
                )
            )

        return EventRuntimeResult(
            event_id=event.event_id,
            character_results=tuple(results),
        )
