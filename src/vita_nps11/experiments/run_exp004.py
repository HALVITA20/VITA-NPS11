
"""Reproducible runner for VITA-EXP-004: Temporal Continuity of Character Experience."""

from __future__ import annotations

import argparse
import json
import math
import platform
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from vita_nps11.character_experience_pipeline import CharacterExperiencePipeline
from vita_nps11.consequence_effect_resolver import (
    ConsequenceEffectResolver,
    ConsequenceEffectRule,
)
from vita_nps11.consequence_engine import ConsequenceProposal
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import EffectOperation
from vita_nps11.domain.events import (
    EventParticipant,
    ParticipantRole,
    WorldEvent,
)
from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource
from vita_nps11.memory.engine import MemoryEngine
from vita_nps11.storage.character_state_store import SQLiteCharacterStateStore
from vita_nps11.storage.sqlite_store import EventChronologyError


EXPERIMENT_ID = "VITA-EXP-004"
EXPERIMENT_VERSION = "0.1.0"
SEED = 420042
UTC = timezone.utc
BASE_TIME = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
CHARACTER_A = "CHARACTER_A"
CHARACTER_B = "CHARACTER_B"


def _event(
    event_id: str,
    occurred_at: datetime,
    description: str,
    participants: tuple[EventParticipant, ...],
) -> WorldEvent:
    return WorldEvent(
        event_id=event_id,
        event_type="continuity_scenario",
        occurred_at=occurred_at,
        description=description,
        participants=participants,
    )


def _make_resolver() -> ConsequenceEffectResolver:
    return ConsequenceEffectResolver(
        {
            "relationship_change": ConsequenceEffectRule(
                consequence_type="relationship_change",
                state_key="trust",
                operation=EffectOperation.ADD,
                value=-0.2,
            )
        }
    )


def _initial_state(character_id: str) -> CharacterState:
    target_id = CHARACTER_B if character_id == CHARACTER_A else CHARACTER_A
    return CharacterState(
        character_id=character_id,
        values={"confidence": 0.7},
        relationships={target_id: {"trust": 0.8}},
    )


def _snapshot_events(store: SQLiteCharacterStateStore) -> tuple[tuple[Any, ...], ...]:
    return tuple(
        (
            item.sequence_number,
            item.event,
            item.previous_hash,
            item.event_hash,
        )
        for item in store.all_events()
    )


def _process_character_experience(
    pipeline: CharacterExperiencePipeline,
    store: SQLiteCharacterStateStore,
    *,
    event: WorldEvent,
    character_id: str,
    source: PerceptionSource,
    role_summary: str,
    trace_id: str,
    consequence_id: str,
    target_character_id: str,
) -> None:
    observed_at = event.occurred_at + timedelta(minutes=1)
    perception = PerceptionRecord(
        trace_id=trace_id,
        character_id=character_id,
        event_id=event.event_id,
        source=source,
        summary=role_summary,
        observed_at=observed_at,
        salience=0.9,
        confidence=0.95,
        context_tags=("continuity", "trust"),
        subject_character_id=target_character_id,
    )
    proposal = ConsequenceProposal(
        consequence_id=consequence_id,
        character_id=character_id,
        source_trace_id=trace_id,
        consequence_type="relationship_change",
        description="The shared incident slightly reduces interpersonal trust.",
        created_at=event.occurred_at + timedelta(minutes=3),
        strength=0.5,
        target_character_id=target_character_id,
    )
    current_state = store.get_character_state(character_id)
    if current_state is None:
        current_state = _initial_state(character_id)

    pipeline.process_experience(
        event=event,
        perception=perception,
        proposal=proposal,
        initial_state=current_state,
        now=event.occurred_at + timedelta(minutes=5),
        context_tags=("continuity", "trust"),
    )


def _create_baseline_data(database_path: Path) -> dict[str, Any]:
    event_1 = _event(
        "EVT-001",
        BASE_TIME,
        "A gate incident is recorded; this event does not establish the gate's exact condition.",
        (
            EventParticipant(CHARACTER_A, ParticipantRole.VICTIM),
            EventParticipant(CHARACTER_B, ParticipantRole.WITNESS),
        ),
    )
    event_2 = _event(
        "EVT-002",
        BASE_TIME + timedelta(hours=1),
        "A subsequent shared incident occurs and is independently recorded.",
        (
            EventParticipant(CHARACTER_A, ParticipantRole.OTHER_PRESENT),
            EventParticipant(CHARACTER_B, ParticipantRole.WITNESS),
        ),
    )

    store = SQLiteCharacterStateStore(database_path)
    try:
        pipeline = CharacterExperiencePipeline(store, _make_resolver())
        for event, index in ((event_1, 1), (event_2, 2)):
            _process_character_experience(
                pipeline,
                store,
                event=event,
                character_id=CHARACTER_A,
                source=PerceptionSource.DIRECT,
                role_summary=(
                    "I saw the gate locked during EVT-001."
                    if index == 1
                    else "I personally experienced the subsequent shared incident."
                ),
                trace_id=f"TRACE-{index:03d}-A",
                consequence_id=f"CONSEQ-{index:03d}-A",
                target_character_id=CHARACTER_B,
            )
            _process_character_experience(
                pipeline,
                store,
                event=event,
                character_id=CHARACTER_B,
                source=PerceptionSource.WITNESSED,
                role_summary=(
                    "I witnessed the gate incident involving CHARACTER_A."
                    if index == 1
                    else "I witnessed the subsequent shared incident."
                ),
                trace_id=f"TRACE-{index:03d}-B",
                consequence_id=f"CONSEQ-{index:03d}-B",
                target_character_id=CHARACTER_A,
            )

        states = {
            character_id: store.get_character_state(character_id)
            for character_id in (CHARACTER_A, CHARACTER_B)
        }
        if any(state is None for state in states.values()):
            raise RuntimeError("baseline character state was not persisted")

        return {
            "events": (event_1, event_2),
            "event_snapshot": _snapshot_events(store),
            "traces": {
                character_id: tuple(
                    item.record
                    for item in store.traces_for_character(character_id)
                )
                for character_id in (CHARACTER_A, CHARACTER_B)
            },
            "consequences": {
                character_id: store.consequences_for_character(character_id)
                for character_id in (CHARACTER_A, CHARACTER_B)
            },
            "states": states,
            "event_chain_valid": store.verify_event_chain(),
            "event_chronology_valid": store.verify_event_chronology(),
        }
    finally:
        store.close()


def _verify_restart_continuity(
    store: SQLiteCharacterStateStore,
    baseline: dict[str, Any],
) -> dict[str, bool]:
    events_restored = tuple(item.event for item in store.all_events()) == baseline["events"]
    traces_restored = all(
        tuple(item.record for item in store.traces_for_character(character_id))
        == baseline["traces"][character_id]
        for character_id in (CHARACTER_A, CHARACTER_B)
    )
    consequences_restored = all(
        store.consequences_for_character(character_id)
        == baseline["consequences"][character_id]
        for character_id in (CHARACTER_A, CHARACTER_B)
    )
    states_restored = all(
        store.get_character_state(character_id) == baseline["states"][character_id]
        for character_id in (CHARACTER_A, CHARACTER_B)
    )
    chain_valid = store.verify_event_chain() and store.verify_event_chronology()
    event_ids = {item.event.event_id for item in store.all_events()}
    traces_by_id = {
        item.record.trace_id: item.record
        for character_id in (CHARACTER_A, CHARACTER_B)
        for item in store.traces_for_character(character_id)
    }
    causal_links_valid = all(
        consequence.source_trace_id in traces_by_id
        and traces_by_id[consequence.source_trace_id].character_id
        == consequence.character_id
        and traces_by_id[consequence.source_trace_id].event_id
        == consequence.source_event_id
        and consequence.source_event_id in event_ids
        for character_id in (CHARACTER_A, CHARACTER_B)
        for consequence in store.consequences_for_character(character_id)
    )

    memory = MemoryEngine(store)
    recalled_ids: dict[str, set[str]] = {}
    for character_id in (CHARACTER_A, CHARACTER_B):
        recalled = memory.recall(
            character_id,
            now=BASE_TIME + timedelta(days=1),
            context_tags=("continuity", "trust"),
            limit=20,
        )
        recalled_ids[character_id] = {item.trace.trace_id for item in recalled}

    expected_ids = {
        CHARACTER_A: {"TRACE-001-A", "TRACE-002-A"},
        CHARACTER_B: {"TRACE-001-B", "TRACE-002-B"},
    }
    memory_hit = all(expected_ids[key].issubset(recalled_ids[key]) for key in expected_ids)
    state_correct = all(
        math.isclose(
            store.get_character_state(character_id).relationship_value_for(
                CHARACTER_B if character_id == CHARACTER_A else CHARACTER_A,
                "trust",
            ),
            0.6,
            rel_tol=0.0,
            abs_tol=1e-9,
        )
        for character_id in (CHARACTER_A, CHARACTER_B)
    )
    return {
        "events_restored": events_restored,
        "traces_restored": traces_restored,
        "consequences_restored": consequences_restored,
        "states_restored": states_restored,
        "event_chain_valid": chain_valid,
        "causal_links_valid": causal_links_valid,
        "memory_retrieval_hit": memory_hit,
        "state_transition_correct": state_correct,
    }


def _add_contradictory_record(store: SQLiteCharacterStateStore) -> WorldEvent:
    event_3 = _event(
        "EVT-003",
        BASE_TIME + timedelta(hours=2),
        "CHARACTER_A receives a second-hand report concerning the gate incident in EVT-001.",
        (EventParticipant(CHARACTER_B, ParticipantRole.OTHER_PRESENT),),
    )
    store.append_event(event_3)
    testimony = PerceptionRecord(
        trace_id="TRACE-003-A-TESTIMONY",
        character_id=CHARACTER_A,
        event_id=event_3.event_id,
        source=PerceptionSource.TESTIMONY,
        summary="A messenger claims the gate was open during EVT-001.",
        observed_at=event_3.occurred_at + timedelta(minutes=5),
        salience=0.85,
        confidence=0.7,
        context_tags=("continuity", "gate", "testimony"),
        subject_character_id=CHARACTER_B,
    )
    MemoryEngine(store).remember(testimony)
    return event_3


def _verify_contradictory_records(
    store: SQLiteCharacterStateStore,
    original_event: WorldEvent,
    testimony_event: WorldEvent,
) -> dict[str, bool]:
    traces = {
        item.record.trace_id: item.record
        for item in store.traces_for_character(CHARACTER_A)
    }
    direct = traces.get("TRACE-001-A")
    testimony = traces.get("TRACE-003-A-TESTIMONY")
    direct_preserved = (
        direct is not None
        and direct.event_id == original_event.event_id
        and direct.source is PerceptionSource.DIRECT
        and "locked" in direct.summary.casefold()
        and store.get_event(original_event.event_id) == original_event
    )
    testimony_preserved = (
        testimony is not None
        and testimony.event_id == testimony_event.event_id
        and testimony.source is PerceptionSource.TESTIMONY
        and "open" in testimony.summary.casefold()
        and testimony.observed_at == testimony_event.occurred_at + timedelta(minutes=5)
        and store.get_event(testimony_event.event_id) == testimony_event
    )
    return {
        # This function is called only after the database has been closed and reopened.
        # Keep the restart requirement explicit in the machine-readable SC-003 result.
        "contradictory_records_restored_after_restart": (
            direct_preserved and testimony_preserved
        ),
        "original_direct_record_preserved": direct_preserved,
        "testimony_record_preserved": testimony_preserved,
        "trace_ids_are_independent": (
            direct is not None and testimony is not None
            and direct.trace_id != testimony.trace_id
        ),
        "source_event_ids_are_distinct": (
            direct is not None and testimony is not None
            and direct.event_id != testimony.event_id
        ),
        "contradictory_content_remains_distinct": (
            direct is not None and testimony is not None
            and direct.summary != testimony.summary
            and "locked" in direct.summary.casefold()
            and "open" in testimony.summary.casefold()
        ),
        "source_and_time_metadata_preserved": (
            direct is not None and testimony is not None
            and direct.source is PerceptionSource.DIRECT
            and testimony.source is PerceptionSource.TESTIMONY
            and direct.observed_at < testimony.observed_at
        ),
    }


def _run_late_event_scenario(store: SQLiteCharacterStateStore) -> dict[str, bool]:
    before = _snapshot_events(store)
    late_event = _event(
        "EVT-LATE",
        BASE_TIME + timedelta(minutes=30),
        "A previously unrecorded event arrives after later events have been stored.",
        (EventParticipant(CHARACTER_A, ParticipantRole.OTHER_PRESENT),),
    )
    rejected = False
    try:
        store.append_event(late_event)
    except EventChronologyError:
        rejected = True

    after_rejection = _snapshot_events(store)
    rejection_safe = (
        rejected
        and after_rejection == before
        and store.get_event("EVT-LATE") is None
        and store.verify_event_chain()
        and store.verify_event_chronology()
    )

    valid_followup = _event(
        "EVT-POST-LATE",
        BASE_TIME + timedelta(hours=2, minutes=10),
        "A chronologically valid event is accepted after the rejected late event.",
        (EventParticipant(CHARACTER_B, ParticipantRole.OTHER_PRESENT),),
    )
    accepted_after_rejection = store.append_event(valid_followup)
    followup_integrity = (
        accepted_after_rejection
        and store.get_event(valid_followup.event_id) == valid_followup
        and store.verify_event_chain()
        and store.verify_event_chronology()
    )
    return {
        "late_event_rejected": rejected,
        "history_unchanged_after_rejection": after_rejection == before,
        "late_event_absent": store.get_event("EVT-LATE") is None,
        "chain_valid_after_rejection": store.verify_event_chain(),
        "chronology_valid_after_rejection": store.verify_event_chronology(),
        "subsequent_valid_write_accepted": accepted_after_rejection,
        "chain_valid_after_followup": followup_integrity,
        "late_event_handled": rejection_safe and followup_integrity,
    }


def _scenario_status(checks: dict[str, bool]) -> str:
    return "PASS" if all(checks.values()) else "FAIL"


def _build_report(result: dict[str, Any]) -> str:
    lines = [
        "# VITA-EXP-004 — Execution Report",
        "",
        f"**Experiment:** `{result['experiment_id']}`  ",
        f"**Version:** `{result['experiment_version']}`  ",
        f"**Execution timestamp:** `{result['execution_timestamp']}`  ",
        f"**Seed:** `{result['seed']}`  ",
        f"**Final status:** **{result['status']}**",
        "",
        "## Hypothesis",
        "",
        "Individual character experience remains available after process restart and retains its links to source events. Late and contradictory information is handled without damaging or silently replacing the previously stored causal history.",
        "",
        "## Execution command",
        "",
        "```bash",
        "PYTHONPATH=src python -m vita_nps11.experiments.run_exp004",
        "```",
        "",
        "## Scenario results",
        "",
    ]
    for scenario in result["scenario_results"]:
        lines.extend([f"### {scenario['scenario_id']} — {scenario['name']}", "", f"**Status:** {scenario['status']}", ""])
        for name, passed in scenario["checks"].items():
            lines.append(f"- {'PASS' if passed else 'FAIL'} — `{name}`")
        lines.append("")
    lines.extend(["## Metrics", "", "| Metric | Result |", "|---|---|"])
    for name, value in result["metrics"].items():
        lines.append(f"| `{name}` | `{str(value).lower()}` |")
    lines.extend(["", "## Measurements", "", "| Measurement | Value |", "|---|---|"])
    for name, value in result["measurements"].items():
        lines.append(f"| `{name}` | `{value}` |")
    lines.extend(["", "## Verification points", "", "| Verification point | Result |", "|---|---|"])
    for name, value in result["verification_points"].items():
        lines.append(f"| `{name}` | `{str(value).lower()}` |")
    lines.extend([
        "",
        "## Limitations",
        "",
        "- This run does not validate autonomous belief formation or belief revision.",
        "- Late-event handling is controlled rejection, not event replay.",
        "- Contradictory records are preserved independently; the system does not decide which account is objectively true.",
        "- No LLM, multi-process concurrency, autonomous goals, or social simulation is tested.",
        "- Results apply only to the deterministic scenarios defined by this experiment.",
        "",
        "## Errors",
        "",
    ])
    if result["error_details"]:
        for error in result["error_details"]:
            lines.append(f"- `{error['type']}`: {error['message']}")
    else:
        lines.append("No execution errors.")
    lines.extend(["", "---", "", f"**Decision:** `{result['status']}` within the scope of VITA-EXP-004 v0.1.0.", ""])
    return "\n".join(lines)


def run_exp004() -> dict[str, Any]:
    execution_timestamp = datetime.now(UTC).isoformat()
    errors: list[dict[str, str]] = []
    scenario_results: list[dict[str, Any]] = []
    metrics = {
        "causal_chain_preserved": False,
        "memory_retrieval_hit": False,
        "state_transition_correct": False,
        "restart_continuity": False,
        "late_event_handled": False,
        "contradictory_info_handled": False,
    }
    measurements: dict[str, Any] = {}
    verification_points = {
        "individual_experience": False,
        "memory_persistence": False,
        "causal_continuity": False,
        "state_continuity": False,
        "late_event_handling": False,
        "contradictory_information": False,
        "world_truth_integrity": False,
    }

    try:
        with tempfile.TemporaryDirectory(prefix="vita_exp004_") as temporary_directory:
            database_path = Path(temporary_directory) / "exp004.sqlite3"
            baseline = _create_baseline_data(database_path)
            measurements.update({
                "baseline_world_events": len(baseline["events"]),
                "baseline_characters": len(baseline["traces"]),
                "baseline_perception_records": sum(
                    len(items) for items in baseline["traces"].values()
                ),
                "baseline_consequence_records": sum(
                    len(items) for items in baseline["consequences"].values()
                ),
                "baseline_character_states": sum(
                    state is not None for state in baseline["states"].values()
                ),
                "baseline_trust_character_a_to_b": baseline["states"][CHARACTER_A].relationship_value_for(CHARACTER_B, "trust"),
                "baseline_trust_character_b_to_a": baseline["states"][CHARACTER_B].relationship_value_for(CHARACTER_A, "trust"),
            })

            # SC-001: close the first store, reopen the same database, and verify continuity.
            store = SQLiteCharacterStateStore(database_path)
            try:
                restart_checks = _verify_restart_continuity(store, baseline)
                scenario_results.append({
                    "scenario_id": "SC-001",
                    "name": "Baseline continuity after process restart",
                    "checks": restart_checks,
                    "status": _scenario_status(restart_checks),
                })
                metrics["restart_continuity"] = all(
                    restart_checks[key]
                    for key in ("events_restored", "traces_restored", "consequences_restored", "states_restored")
                )
                metrics["memory_retrieval_hit"] = restart_checks["memory_retrieval_hit"]
                metrics["state_transition_correct"] = restart_checks["state_transition_correct"]
                measurements["expected_memory_records_recalled_after_restart"] = 4 if restart_checks["memory_retrieval_hit"] else 0
                measurements["restored_trust_character_a_to_b"] = store.get_character_state(CHARACTER_A).relationship_value_for(CHARACTER_B, "trust")
                measurements["restored_trust_character_b_to_a"] = store.get_character_state(CHARACTER_B).relationship_value_for(CHARACTER_A, "trust")
                metrics["causal_chain_preserved"] = (
                    restart_checks["traces_restored"]
                    and restart_checks["consequences_restored"]
                    and restart_checks["event_chain_valid"]
                    and restart_checks["causal_links_valid"]
                )
                verification_points["individual_experience"] = all(
                    len(baseline["traces"][character_id]) == 2
                    for character_id in (CHARACTER_A, CHARACTER_B)
                )
                verification_points["memory_persistence"] = restart_checks["memory_retrieval_hit"] and restart_checks["traces_restored"]
                verification_points["causal_continuity"] = metrics["causal_chain_preserved"]
                verification_points["state_continuity"] = restart_checks["states_restored"] and restart_checks["state_transition_correct"]

                # SC-003: preserve a contradictory testimony as a separate trace.
                testimony_event = _add_contradictory_record(store)
                world_truth_before_late_event = store.get_event("EVT-001")
            finally:
                store.close()

            # Reopen again to verify that both contradictory accounts remain independently available.
            store = SQLiteCharacterStateStore(database_path)
            try:
                sc003_checks = _verify_contradictory_records(
                    store,
                    baseline["events"][0],
                    testimony_event,
                )
                sc003_checks["original_world_event_unchanged"] = (
                    store.get_event("EVT-001") == world_truth_before_late_event
                )
                scenario_results.append({
                    "scenario_id": "SC-003",
                    "name": "Contradictory information preservation",
                    "checks": sc003_checks,
                    "status": _scenario_status(sc003_checks),
                })
                metrics["contradictory_info_handled"] = all(sc003_checks.values())
                measurements["contradictory_records_preserved_for_character_a"] = sum(
                    item.record.trace_id in {"TRACE-001-A", "TRACE-003-A-TESTIMONY"}
                    for item in store.traces_for_character(CHARACTER_A)
                )
                verification_points["contradictory_information"] = metrics["contradictory_info_handled"]
                verification_points["world_truth_integrity"] = sc003_checks["original_world_event_unchanged"]

                # SC-002: reject an out-of-order event without damaging history.
                late_checks = _run_late_event_scenario(store)
                scenario_results.append({
                    "scenario_id": "SC-002",
                    "name": "Controlled late-event rejection",
                    "checks": late_checks,
                    "status": _scenario_status(late_checks),
                })
                metrics["late_event_handled"] = late_checks["late_event_handled"]
                measurements["late_event_attempts"] = 1
                measurements["late_event_rejections"] = 1 if late_checks["late_event_rejected"] else 0
                measurements["valid_events_accepted_after_late_rejection"] = 1 if late_checks["subsequent_valid_write_accepted"] else 0
                measurements["final_world_event_count"] = len(store.all_events())
                verification_points["late_event_handling"] = metrics["late_event_handled"]
            finally:
                store.close()

    except Exception as exc:  # Keep a machine-readable failure artifact on unexpected errors.
        errors.append({"type": type(exc).__name__, "message": str(exc)})

    scenario_order = {"SC-001": 1, "SC-002": 2, "SC-003": 3}
    scenario_results.sort(
        key=lambda item: scenario_order.get(item["scenario_id"], 99)
    )
    all_checks = list(metrics.values()) + list(verification_points.values())
    status = "PASS" if all(all_checks) and not errors and all(
        item["status"] == "PASS" for item in scenario_results
    ) else "FAIL"

    return {
        "experiment_id": EXPERIMENT_ID,
        "experiment_version": EXPERIMENT_VERSION,
        "seed": SEED,
        "execution_timestamp": execution_timestamp,
        "scenario_results": scenario_results,
        "metrics": metrics,
        "measurements": measurements,
        "verification_points": verification_points,
        "status": status,
        "error_details": errors,
        "test_environment": {
            "python_version": sys.version,
            "python_implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "sqlite_version": sqlite3.sqlite_version,
            "database_mode": "temporary file-backed SQLite database per run",
            "randomized_decisions": False,
        },
        "interpretation_limit": (
            "A PASS confirms only the defined persistence, restart, causal-link, "
            "late-event rejection, and contradictory-record scenarios. It does "
            "not establish belief revision, event replay, autonomous cognition, "
            "multi-process concurrency, or social simulation."
        ),
    }


def _normalize_output_numbers(value: Any) -> Any:
    """Round floating-point values for readable, stable result artifacts.

    This is applied only when serializing/reporting results; experiment calculations
    and comparisons continue to use their original full-precision values.
    """
    if isinstance(value, float):
        rounded = round(value, 10)
        # Avoid displaying negative zero in generated artifacts.
        return 0.0 if rounded == 0 else rounded
    if isinstance(value, dict):
        return {key: _normalize_output_numbers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalize_output_numbers(item) for item in value]
    if isinstance(value, tuple):
        return [_normalize_output_numbers(item) for item in value]
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("experiments/EXP-004/results"),
        help="Directory for the JSON result and Markdown report.",
    )
    args = parser.parse_args()

    # Normalize presentation only; do not alter calculations or PASS/FAIL decisions.
    result = _normalize_output_numbers(run_exp004())
    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "exp004-results.json"
    report_path = args.output_dir / "EXP-004_REPORT.md"
    json_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    report_path.write_text(_build_report(result), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"\nResults written to: {json_path}")
    print(f"Report written to: {report_path}")
    if result["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
