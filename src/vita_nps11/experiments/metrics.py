"""Operational metrics for VITA-EXP-001."""

from __future__ import annotations

from dataclasses import asdict

from vita_nps11.experiments.decision_baseline import DecisionAction, DecisionOutcome

_ACTION_SEVERITY = {
    DecisionAction.COOPERATE: 0,
    DecisionAction.CAUTIOUS: 1,
    DecisionAction.REFUSE: 2,
}


def calculate_metrics(
    control: tuple[DecisionOutcome, ...],
    experimental: tuple[DecisionOutcome, ...],
) -> dict[str, float | int]:
    """Compare memory-disabled and memory-enabled decisions.

    CIS is the mean positive increase in action severity, normalized to [0, 1].
    DC is the fraction of pairwise comparisons whose action severity follows
    the ordering of retrieved evidence strength. Both are scenario-level
    descriptive metrics, not validated general-purpose psychological measures.
    """
    control_by_character = {item.character_id: item for item in control}
    if not experimental:
        raise ValueError("at least one experimental decision is required")
    if set(control_by_character) != {item.character_id for item in experimental}:
        raise ValueError("control and experimental character sets must match")

    shifts = []
    for item in experimental:
        baseline = control_by_character[item.character_id]
        delta = _ACTION_SEVERITY[item.action] - _ACTION_SEVERITY[baseline.action]
        shifts.append(max(0, delta) / 2.0)

    pairs = []
    for index, left in enumerate(experimental):
        for right in experimental[index + 1:]:
            score_delta = left.evidence_score - right.evidence_score
            action_delta = (
                _ACTION_SEVERITY[left.action] - _ACTION_SEVERITY[right.action]
            )
            if score_delta == 0:
                pairs.append(1.0 if action_delta == 0 else 0.0)
            else:
                pairs.append(1.0 if score_delta * action_delta >= 0 else 0.0)

    return {
        "consequence_influence_score": sum(shifts) / len(shifts),
        "decision_consistency": sum(pairs) / len(pairs) if pairs else 1.0,
        "decision_shift_rate": sum(
            item.action != control_by_character[item.character_id].action
            for item in experimental
        ) / len(experimental),
        "decision_count": len(experimental),
    }
