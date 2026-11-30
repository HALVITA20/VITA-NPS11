"""Immutable provenance for a persisted character-state application."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, slots=True)
class StateApplicationProvenance:
    """Evidence linking one applied effect to its causal source and snapshots."""

    application_id: str
    character_id: str
    effect_id: str
    consequence_id: str
    source_trace_id: str
    source_event_id: str
    applied_at: datetime
    previous_state_fingerprint: str
    resulting_state_fingerprint: str

    def __post_init__(self) -> None:
        for field_name in (
            "application_id", "character_id", "effect_id",
            "consequence_id", "source_trace_id", "source_event_id",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")

        if self.application_id != self.effect_id:
            raise ValueError("application_id must equal effect_id")

        if (
            not isinstance(self.applied_at, datetime)
            or self.applied_at.tzinfo is None
            or self.applied_at.utcoffset() is None
        ):
            raise ValueError("applied_at must be a timezone-aware datetime")

        for field_name in (
            "previous_state_fingerprint", "resulting_state_fingerprint",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
                raise ValueError(f"{field_name} must be a lowercase SHA-256 hex digest")
