"""Runner for VITA-EXP-001: Persistence of Consequence Memory."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from vita_nps11.experiments.decision_baseline import DecisionEngine
from vita_nps11.experiments.metrics import calculate_metrics
from vita_nps11.experiments.scenarios import build_betrayal_scenario
from vita_nps11.memory.engine import MemoryEngine
from vita_nps11.storage.sqlite_store import SQLiteStore


def run_exp001() -> dict:
    scenario = build_betrayal_scenario()
    decision_engine = DecisionEngine()
    with SQLiteStore() as store:
        store.append_event(scenario.event)
        memory = MemoryEngine(store)
        for perception in scenario.perceptions:
            memory.remember(perception)

        control = []
        experimental = []
        memory_evidence = {}
        for character_id in scenario.decision_characters:
            recalled = memory.recall(
                character_id,
                now=scenario.decision_time,
                context_tags=("betrayal", "trust"),
                limit=20,
            )
            relevant = tuple(
                item for item in recalled
                if item.trace.event_id == scenario.event.event_id
                and item.trace.subject_character_id == scenario.target_character_id
            )
            evidence_score = max(
                (item.score.final_score for item in relevant), default=0.0
            )
            memory_evidence[character_id] = {
                "recalled_memory_count": len(relevant),
                "evidence_score": evidence_score,
                "memory_summaries": [item.trace.summary for item in relevant],
            }
            control.append(decision_engine.decide(
                character_id=character_id,
                target_character_id=scenario.target_character_id,
                evidence_score=0.0,
                recalled_memory_count=0,
            ))
            experimental.append(decision_engine.decide(
                character_id=character_id,
                target_character_id=scenario.target_character_id,
                evidence_score=evidence_score,
                recalled_memory_count=len(relevant),
            ))

        metrics = calculate_metrics(tuple(control), tuple(experimental))
        all_memories = {
            item.character_id: len(store.traces_for_character(item.character_id))
            for item in scenario.perceptions
        }
        return {
            "experiment_id": "VITA-EXP-001",
            "title": "Persistence of Consequence Memory",
            "scenario": "betrayal_after_30_day_time_skip",
            "event_chain_valid": store.verify_event_chain(),
            "event_id": scenario.event.event_id,
            "decision_time": scenario.decision_time.isoformat(),
            "memory_trace_counts": all_memories,
            "memory_evidence": memory_evidence,
            "control_decisions": [
                {**asdict(item), "action": item.action.value} for item in control
            ],
            "experimental_decisions": [
                {**asdict(item), "action": item.action.value} for item in experimental
            ],
            "metrics": metrics,
            "interpretation_limit": (
                "This deterministic toy experiment tests the memory-to-decision "
                "pipeline, not human-like cognition, consciousness, or general NPC autonomy."
            ),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("exp001-results.json"))
    args = parser.parse_args()
    result = run_exp001()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"\nResults written to: {args.output}")


if __name__ == "__main__":
    main()
