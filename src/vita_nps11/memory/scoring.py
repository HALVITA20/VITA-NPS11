
"""Explicit, inspectable memory-strength and contextual retrieval scoring."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime


def _validate_finite_number(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be numeric")

    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")


def _validate_unit_interval(name: str, value: float) -> None:
    _validate_finite_number(name, value)

    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be within [0, 1]")


def _validate_weights(
    name: str,
    weights: tuple[tuple[str, float], ...],
) -> None:
    if not isinstance(weights, tuple):
        raise TypeError(f"{name} must be a tuple")

    seen_keys: set[str] = set()

    for entry in weights:
        if not isinstance(entry, tuple) or len(entry) != 2:
            raise ValueError(
                f"each entry in {name} must be a pair"
            )

        key, value = entry

        if not isinstance(key, str) or not key.strip():
            raise ValueError(
                f"keys in {name} must be non-empty strings"
            )

        if key in seen_keys:
            raise ValueError(f"duplicate key in {name}: {key}")

        seen_keys.add(key)
        _validate_unit_interval(f"{name}[{key}]", value)


def _normalize_tags(name: str, tags: tuple[str, ...]) -> tuple[str, ...]:
    if not isinstance(tags, tuple):
        raise TypeError(f"{name} must be a tuple")

    normalized: set[str] = set()

    for tag in tags:
        if not isinstance(tag, str):
            raise TypeError(f"each item in {name} must be a string")

        cleaned = tag.strip().casefold()

        if cleaned:
            normalized.add(cleaned)

    return tuple(sorted(normalized))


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
        _validate_finite_number(
            "half_life_days",
            self.half_life_days,
        )

        if self.half_life_days <= 0:
            raise ValueError(
                "half_life_days must be greater than zero"
            )

        _validate_weights("role_weights", self.role_weights)
        _validate_weights("source_weights", self.source_weights)

        _validate_unit_interval(
            "context_match_factor",
            self.context_match_factor,
        )
        _validate_unit_interval(
            "context_mismatch_factor",
            self.context_mismatch_factor,
        )
        _validate_unit_interval(
            "context_unspecified_factor",
            self.context_unspecified_factor,
        )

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
    """Calculate a validated, inspectable memory relevance score.

    All numeric scoring inputs must be finite values within [0, 1].
    Tag collections must be tuples containing strings.
    Both tag collections are normalized before contextual comparison.
    """

    if not isinstance(policy, MemoryPolicy):
        raise TypeError("policy must be a MemoryPolicy")

    for name, value in (
        ("salience", salience),
        ("confidence", confidence),
        ("role_weight", role_weight),
        ("source_weight", source_weight),
    ):
        _validate_unit_interval(name, value)

    if not isinstance(now, datetime):
        raise TypeError("now must be a datetime")

    if not isinstance(observed_at, datetime):
        raise TypeError("observed_at must be a datetime")

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")

    if (
        observed_at.tzinfo is None
        or observed_at.utcoffset() is None
    ):
        raise ValueError("observed_at must be timezone-aware")

    normalized_memory_tags = _normalize_tags(
        "memory_tags",
        memory_tags,
    )
    normalized_query_tags = _normalize_tags(
        "query_tags",
        query_tags,
    )

    if now < observed_at:
        age_days = 0.0
    else:
        age_days = (
            now - observed_at
        ).total_seconds() / 86400.0

    # Half-life decay: after `half_life_days`,
    # the temporal contribution is 0.5.
    decay = math.exp(
        -math.log(2.0) * age_days / policy.half_life_days
    )

    if not normalized_query_tags or not normalized_memory_tags:
        context_factor = policy.context_unspecified_factor
    elif set(normalized_query_tags).intersection(
        normalized_memory_tags
    ):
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
