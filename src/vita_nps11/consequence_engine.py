
"""Controlled creation and persistence of character consequences.

The engine does not let an LLM directly modify character state.
It accepts an explicit consequence proposal, verifies its source memory,
applies deterministic policy checks, and persists the resulting record.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import isfinite

from vita_nps11.domain.consequences import ConsequenceRecord
from vita_nps11.storage.sqlite_store import SQLiteStore


class UnknownSourceTraceError(KeyError):
    """Raised when a proposal references memory that does not exist."""


class ConsequenceRejectedError(ValueError):
    """Raised when a proposal violates consequence policy."""


def _validate_finite_number(name: str, value: float) -> None:
    """Reject booleans, non-numeric values and non-finite numbers."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be numeric")

    if not isfinite(value):
        raise ValueError(f"{name} must be finite")


def _validate_unit_interval(name: str, value: float) -> None:
    """Validate a finite numeric value in the inclusive range [0, 1]."""

    _validate_finite_number(name, value)

    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be within [0, 1]")


def _validate_aware_datetime(name: str, value: datetime) -> None:
    """Require a valid timezone-aware datetime."""

    if not isinstance(value, datetime):
        raise TypeError(f"{name} must be a datetime")

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")


@dataclass(frozen=True, slots=True)
class ConsequenceProposal:
    """A proposed persistent effect of one character's experience.

    The source event is deliberately omitted. The engine obtains it
    from the stored memory trace rather than trusting caller input.
    """

    consequence_id: str
    character_id: str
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

        _validate_aware_datetime("created_at", self.created_at)
        _validate_unit_interval("strength", self.strength)


@dataclass(frozen=True, slots=True)
class ConsequencePolicy:
    """Deterministic eligibility thresholds.

    These values are prototype parameters, not universal psychological
    constants. They can be adjusted and experimentally evaluated.
    """

    min_salience: float = 0.25
    min_confidence: float = 0.50

    def __post_init__(self) -> None:
        _validate_unit_interval(
            "min_salience",
            self.min_salience,
        )
        _validate_unit_interval(
            "min_confidence",
            self.min_confidence,
        )


class ConsequenceEngine:
    """Validates and persists proposed character consequences.

    The engine is intentionally deterministic. It does not invent
    consequences, interpret events with an LLM, or modify memories.
    Those responsibilities can be introduced as separate components.
    """

    def __init__(
        self,
        store: SQLiteStore,
        policy: ConsequencePolicy | None = None,
    ) -> None:
        self.store = store

        if policy is not None and not isinstance(
            policy,
            ConsequencePolicy,
        ):
            raise TypeError("policy must be a ConsequencePolicy or None")

        self.policy = (
            policy if policy is not None else ConsequencePolicy()
        )

    def submit(self, proposal: ConsequenceProposal) -> bool:
        """Validate a proposal and persist its consequence.

        Returns True when a new consequence is stored.
        Returns False when an identical consequence already exists.
        """

        if not isinstance(proposal, ConsequenceProposal):
            raise TypeError(
                "proposal must be a ConsequenceProposal"
            )

        traces = self.store.traces_for_character(
            proposal.character_id
        )

        source_trace = next(
            (
                stored.record
                for stored in traces
                if stored.record.trace_id == proposal.source_trace_id
            ),
            None,
        )

        if source_trace is None:
            raise UnknownSourceTraceError(
                proposal.source_trace_id
            )

        if source_trace.salience < self.policy.min_salience:
            raise ConsequenceRejectedError(
                "source memory salience is below the policy threshold"
            )

        if source_trace.confidence < self.policy.min_confidence:
            raise ConsequenceRejectedError(
                "source memory confidence is below the policy threshold"
            )

        if proposal.created_at < source_trace.observed_at:
            raise ConsequenceRejectedError(
                "a consequence cannot predate its source experience"
            )

        record = ConsequenceRecord(
            consequence_id=proposal.consequence_id,
            character_id=proposal.character_id,
            source_event_id=source_trace.event_id,
            source_trace_id=source_trace.trace_id,
            consequence_type=proposal.consequence_type,
            description=proposal.description,
            created_at=proposal.created_at,
            strength=proposal.strength,
            target_character_id=proposal.target_character_id,
        )

        return self.store.add_consequence(record)
