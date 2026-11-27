"""Explicit, inspectable memory-strength and contextual retrieval scoring."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class MemoryPolicy:
    """Prototype coefficients; they are configurable hypotheses, not facts."""

    half_life_days: float = 30.0
    role_weights: tuple[tuple[str, float], ...] = (
        ("victim", 1.00),
        ("perpetrator", 0.95),
        ("witness", 0.75),
        ("other_present", 0.45),
        ("not_participant", 1.0),
    )
    source_weights: tuple[tuple[str, float], ...] = (
        ("direct", 1.00),
        ("witnessed", 0.90),
        ("testimony", 0.55),
        ("document", 0.70),
        ("inference", 0.40),
    )
    context_match_factor: float = 1.0
    context_mismatch_factor: float = 0.55
    context_unspecified_factor: float = 0.80

    def __post_init__(self) -> None:
        if self.half_life_days <= 0:
            raise ValueError("half_life_days must be greater than zero")
        for _, value in (*self.role_weights, *self.source_weights):
            if not 0.0 <= value <= 1.0:
                raise ValueError("all weights must be within [0, 1]")
        for value in (
            self.context_match_factor,
            self.context_mismatch_factor,
            self.context_unspecified_factor,
        ):
            if not 0.0 <= value <= 1.0:
                raise ValueError("context factors must be within [0, 1]")

    def role_weight(self, role: str) -> float:
        return dict(self.role_weights).get(role, 0.0)

    def source_weight(self, source: str) -> float:
        return dict(self.source_weights).get(source, 0.0)


@dataclass(frozen=True, slots=True)
class ScoreBreakdown:
    age_days: float
    temporal_decay: float
    salience: float
    confidence: float
    role_weight: float
    source_weight: float
    context_factor: float
    final_score: float


def score_memory(
    *,
    observed_at: datetime,
    now: datetime,
    salience: float,
    confidence: float,
    role_weight: float,
    source_weight: float,
    memory_tags: tuple[str, ...],
    query_tags: tuple[str, ...],
    policy: MemoryPolicy,
) -> ScoreBreakdown:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    if observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise ValueError("observed_at must be timezone-aware")
    if now < observed_at:
        age_days = 0.0
    else:
        age_days = (now - observed_at).total_seconds() / 86400.0

    # Half-life decay: after `half_life_days`, temporal contribution is 0.5.
    decay = math.exp(-math.log(2.0) * age_days / policy.half_life_days)

    if not query_tags or not memory_tags:
        context_factor = policy.context_unspecified_factor
    elif set(query_tags).intersection(memory_tags):
        context_factor = policy.context_match_factor
    else:
        context_factor = policy.context_mismatch_factor

    final = (
        salience
        * confidence
        * role_weight
        * source_weight
        * decay
        * context_factor
    )

    return ScoreBreakdown(
        age_days=age_days,
        temporal_decay=decay,
        salience=salience,
        confidence=confidence,
        role_weight=role_weight,
        source_weight=source_weight,
        context_factor=context_factor,
        final_score=final,
    )
