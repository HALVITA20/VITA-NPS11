"""Small deterministic decision policy used only as an EXP-001 instrument."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class DecisionAction(str, Enum):
    COOPERATE = "cooperate"
    CAUTIOUS = "cautious"
    REFUSE = "refuse"


@dataclass(frozen=True, slots=True)
class DecisionOutcome:
    character_id: str
    target_character_id: str
    evidence_score: float
    action: DecisionAction
    recalled_memory_count: int


@dataclass(frozen=True, slots=True)
class DecisionPolicy:
    cautious_threshold: float = 0.20
    refuse_threshold: float = 0.38

    def __post_init__(self) -> None:
        if not 0.0 <= self.cautious_threshold < self.refuse_threshold <= 1.0:
            raise ValueError("thresholds must satisfy 0 <= cautious < refuse <= 1")


class DecisionEngine:
    """Maps retrieved evidence strength to a bounded action category.

    This is deliberately not an LLM or a complete NPC mind. It is a transparent
    baseline instrument for testing whether retrieved memory changes a decision.
    """

    def __init__(self, policy: DecisionPolicy | None = None) -> None:
        self.policy = policy or DecisionPolicy()

    def decide(
        self,
        *,
        character_id: str,
        target_character_id: str,
        evidence_score: float,
        recalled_memory_count: int,
    ) -> DecisionOutcome:
        if not 0.0 <= evidence_score <= 1.0:
            raise ValueError("evidence_score must be within [0, 1]")
        if recalled_memory_count < 0:
            raise ValueError("recalled_memory_count must not be negative")
        if evidence_score >= self.policy.refuse_threshold:
            action = DecisionAction.REFUSE
        elif evidence_score >= self.policy.cautious_threshold:
            action = DecisionAction.CAUTIOUS
        else:
            action = DecisionAction.COOPERATE
        return DecisionOutcome(
            character_id=character_id,
            target_character_id=target_character_id,
            evidence_score=evidence_score,
            action=action,
            recalled_memory_count=recalled_memory_count,
        )
