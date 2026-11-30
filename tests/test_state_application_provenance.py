"""Regression tests for the complete C3A state-application provenance chain."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import sqlite3

import pytest

from vita_nps11.character_experience_pipeline import CharacterExperiencePipeline
from vita_nps11.consequence_effect_resolver import (
    ConsequenceEffectResolver,
    ConsequenceEffectRule,
)
from vita_nps11.consequence_engine import ConsequenceProposal
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import (
    CharacterStateEffect,
    EffectOperation,
)
from vita_nps11.domain.consequences import ConsequenceRecord
from vita_nps11.domain.events import EventParticipant, ParticipantRole, WorldEvent
from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource
from vita_nps11.domain.state_application_provenance import StateApplicationProvenance
from vita_nps11.storage.character_state_store import (
    DuplicateAppliedEffectError,
    InvalidProvenanceChainError,
    MissingProvenanceSourceError,
    SQLiteCharacterStateStore,
)

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def make_pipeline(store):
    resolver = ConsequenceEffectResolver({
        "relationship_change": ConsequenceEffectRule(
            consequence_type="relationship_change",
            state_key="trust",
            operation=EffectOperation.ADD,
            value=-0.2,
        )
    })
    return CharacterExperiencePipeline(store=store, effect_resolver=resolver)


def process(store):
    return make_pipeline(store).process_experience(
        event=WorldEvent(
            event_id="PROV-EVENT-1",
            event_type="betrayal",
            occurred_at=NOW,
            description="A companion betrayed the character.",
            participants=(
                EventParticipant("victim", ParticipantRole.VICTIM),
                EventParticipant("traitor", ParticipantRole.PERPETRATOR),
            ),
        ),
        perception=PerceptionRecord(
            trace_id="PROV-TRACE-1",
            character_id="victim",
            event_id="PROV-EVENT-1",
            source=PerceptionSource.DIRECT,
            summary="I witnessed the betrayal.",
            observed_at=NOW + timedelta(minutes=1),
            salience=0.9,
            confidence=0.95,
            context_tags=("betrayal",),
            subject_character_id="traitor",
        ),
        proposal=ConsequenceProposal(
            consequence_id="PROV-CONSEQUENCE-1",
            character_id="victim",
            source_trace_id="PROV-TRACE-1",
            consequence_type="relationship_change",
            description="Trust was damaged.",
            created_at=NOW + timedelta(minutes=2),
            strength=0.8,
            target_character_id="traitor",
        ),
        initial_state=CharacterState(
            character_id="victim",
            values={"confidence": 0.7},
            relationships={"traitor": {"trust": 0.8}},
        ),
        now=NOW + timedelta(minutes=3),
        context_tags=("betrayal",),
    )


def seed_chain(store, suffix="A", character_id="victim"):
    event_id = f"SEED-EVENT-{suffix}"
    trace_id = f"SEED-TRACE-{suffix}"
    consequence_id = f"SEED-CONSEQUENCE-{suffix}"
    event_time = NOW + (timedelta(minutes=10) if suffix == "B" else timedelta())
    store.append_event(WorldEvent(
        event_id=event_id,
        event_type="betrayal",
        occurred_at=event_time,
        description="Seed event.",
        participants=(EventParticipant(character_id, ParticipantRole.VICTIM),),
    ))
    store.add_memory_trace(
        PerceptionRecord(
            trace_id=trace_id,
            character_id=character_id,
            event_id=event_id,
            source=PerceptionSource.DIRECT,
            summary="Seed perception.",
            observed_at=event_time + timedelta(minutes=1),
            salience=0.8,
            confidence=0.9,
            context_tags=("seed",),
        ),
        role_weight=1.0,
        source_weight=1.0,
    )
    store.add_consequence(ConsequenceRecord(
        consequence_id=consequence_id,
        character_id=character_id,
        source_event_id=event_id,
        source_trace_id=trace_id,
        consequence_type="relationship_change",
        description="Seed consequence.",
        created_at=event_time + timedelta(minutes=2),
        strength=0.8,
        target_character_id="other",
    ))
    effect = CharacterStateEffect(
        effect_id=f"SEED-EFFECT-{suffix}",
        consequence_id=consequence_id,
        character_id=character_id,
        state_key="trust",
        operation=EffectOperation.ADD,
        value=-0.1,
        created_at=event_time + timedelta(minutes=3),
        target_character_id="other",
    )
    initial = CharacterState(character_id, {"confidence": 0.7}, {"other": {"trust": 0.8}})
    updated = CharacterState(character_id, {"confidence": 0.7}, {"other": {"trust": 0.7}})
    return effect, initial, updated, event_id, trace_id, consequence_id


def table_count(store, table):
    return store._connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_prov_001_002_valid_chain_is_persisted_and_identifiers_are_preserved():
    store = SQLiteCharacterStateStore()
    try:
        result = process(store)
        provenance = store.get_state_application_provenance(result.effect.effect_id)
        assert isinstance(provenance, StateApplicationProvenance)
        assert provenance.application_id == result.effect.effect_id
        assert provenance.character_id == "victim"
        assert provenance.effect_id == result.effect.effect_id
        assert provenance.consequence_id == "PROV-CONSEQUENCE-1"
        assert provenance.source_trace_id == "PROV-TRACE-1"
        assert provenance.source_event_id == "PROV-EVENT-1"
        assert store.verify_state_application_result(result.effect.effect_id, result.state)
    finally:
        store.close()


def test_prov_003_character_ownership_mismatch_is_rejected_without_partial_write():
    store = SQLiteCharacterStateStore()
    try:
        effect, initial, updated, _, _, consequence_id = seed_chain(store)
        store._connection.execute(
            "UPDATE consequences SET character_id = 'someone-else' WHERE consequence_id = ?",
            (consequence_id,),
        )
        with pytest.raises(InvalidProvenanceChainError):
            store.apply_effect_once(effect, initial, updated, require_provenance=True)
        assert table_count(store, "applied_character_effects") == 0
        assert table_count(store, "state_application_provenance") == 0
        assert store.get_character_state("victim") is None
    finally:
        store.close()


def test_prov_004_consequence_to_trace_mismatch_is_rejected():
    store = SQLiteCharacterStateStore()
    try:
        effect, initial, updated, _, _, consequence_id = seed_chain(store, "A")
        _, _, _, _, trace_b, _ = seed_chain(store, "B")
        store._connection.execute(
            "UPDATE consequences SET source_trace_id = ? WHERE consequence_id = ?",
            (trace_b, consequence_id),
        )
        with pytest.raises(InvalidProvenanceChainError):
            store.apply_effect_once(effect, initial, updated, require_provenance=True)
        assert table_count(store, "state_application_provenance") == 0
    finally:
        store.close()


def test_prov_005_trace_to_event_mismatch_is_rejected():
    store = SQLiteCharacterStateStore()
    try:
        effect, initial, updated, _, trace_a, _ = seed_chain(store, "A")
        _, _, _, event_b, _, _ = seed_chain(store, "B")
        store._connection.execute(
            "UPDATE memory_traces SET event_id = ? WHERE trace_id = ?",
            (event_b, trace_a),
        )
        with pytest.raises(InvalidProvenanceChainError):
            store.apply_effect_once(effect, initial, updated, require_provenance=True)
        assert table_count(store, "state_application_provenance") == 0
    finally:
        store.close()


def test_prov_006_effect_to_consequence_mismatch_is_detected_on_verification():
    store = SQLiteCharacterStateStore()
    try:
        result = process(store)
        tampered = replace(result.effect, consequence_id="another-consequence")
        store._connection.execute(
            "UPDATE applied_character_effects SET payload_json = ? WHERE effect_id = ?",
            (store._canonical_json(tampered.to_record()), result.effect.effect_id),
        )
        assert store.verify_state_application_result(result.effect.effect_id) is False
        with pytest.raises(InvalidProvenanceChainError):
            store.get_state_application_provenance(result.effect.effect_id)
    finally:
        store.close()


def test_prov_007_missing_source_is_rejected_when_provenance_is_required():
    store = SQLiteCharacterStateStore()
    try:
        effect = CharacterStateEffect(
            effect_id="missing-source-effect",
            consequence_id="missing-consequence",
            character_id="victim",
            state_key="trust",
            operation=EffectOperation.ADD,
            value=-0.1,
            created_at=NOW,
        )
        initial = CharacterState("victim", {"confidence": 0.7}, {})
        updated = CharacterState("victim", {"confidence": 0.6}, {})
        with pytest.raises(MissingProvenanceSourceError):
            store.apply_effect_once(effect, initial, updated, require_provenance=True)
        assert table_count(store, "applied_character_effects") == 0
        assert table_count(store, "state_application_provenance") == 0
        assert store.get_character_state("victim") is None
    finally:
        store.close()


def test_prov_008_identical_application_is_idempotent():
    store = SQLiteCharacterStateStore()
    try:
        first = process(store)
        second = process(store)
        assert second.effect.effect_id == first.effect.effect_id
        assert second.state == first.state
        assert table_count(store, "applied_character_effects") == 1
        assert table_count(store, "state_application_provenance") == 1
    finally:
        store.close()


def test_prov_009_same_application_id_with_different_content_is_rejected():
    store = SQLiteCharacterStateStore()
    try:
        result = process(store)
        conflicting = replace(result.effect, value=-0.4)
        initial = CharacterState(
            "victim", {"confidence": 0.7},
            {"traitor": {"trust": 0.8}},
        )
        updated = CharacterState(
            "victim", {"confidence": 0.7},
            {"traitor": {"trust": 0.4}},
        )
        with pytest.raises(DuplicateAppliedEffectError):
            store.apply_effect_once(conflicting, initial, updated, require_provenance=True)
        assert table_count(store, "state_application_provenance") == 1
    finally:
        store.close()


def test_prov_010_provenance_write_failure_rolls_back_effect_and_state():
    store = SQLiteCharacterStateStore()
    try:
        store._connection.execute(
            """CREATE TRIGGER reject_provenance_insert
               BEFORE INSERT ON state_application_provenance
               BEGIN SELECT RAISE(ABORT, 'forced provenance write failure'); END"""
        )
        with pytest.raises(sqlite3.IntegrityError, match="forced provenance write failure"):
            process(store)
        assert table_count(store, "world_events") == 0
        assert table_count(store, "memory_traces") == 0
        assert table_count(store, "consequences") == 0
        assert table_count(store, "applied_character_effects") == 0
        assert table_count(store, "character_states") == 0
        assert table_count(store, "state_application_provenance") == 0
    finally:
        store.close()


def test_prov_011_fingerprints_are_deterministic_for_identical_states():
    first_store = SQLiteCharacterStateStore()
    second_store = SQLiteCharacterStateStore()
    try:
        first = process(first_store)
        second = process(second_store)
        first_prov = first_store.get_state_application_provenance(first.effect.effect_id)
        second_prov = second_store.get_state_application_provenance(second.effect.effect_id)
        assert first_prov.previous_state_fingerprint == second_prov.previous_state_fingerprint
        assert first_prov.resulting_state_fingerprint == second_prov.resulting_state_fingerprint
    finally:
        first_store.close()
        second_store.close()


def test_prov_012_modified_resulting_state_does_not_validate():
    store = SQLiteCharacterStateStore()
    try:
        result = process(store)
        modified = CharacterState("victim", {"confidence": 0.1}, {})
        assert store.verify_state_application_result(result.effect.effect_id, modified) is False
        assert store.verify_state_application_result(result.effect.effect_id, result.state) is True
    finally:
        store.close()


def test_prov_013_provenance_survives_database_reopen(tmp_path):
    path = tmp_path / "provenance.sqlite"
    first = SQLiteCharacterStateStore(path)
    result = process(first)
    effect_id = result.effect.effect_id
    first.close()
    second = SQLiteCharacterStateStore(path)
    try:
        assert second.get_state_application_provenance(effect_id) is not None
        assert second.verify_state_application_result(effect_id, result.state)
    finally:
        second.close()


def test_prov_014_character_scoped_retrieval_filters_at_storage_layer():
    store = SQLiteCharacterStateStore()
    try:
        victim_result = process(store)
        other_effect, other_initial, other_updated, _, _, _ = seed_chain(
            store,
            suffix="B",
            character_id="another-character",
        )
        store.apply_effect_once(
            other_effect,
            other_initial,
            other_updated,
            require_provenance=True,
        )

        victim_records = store.list_state_application_provenance("victim")
        other_records = store.list_state_application_provenance("another-character")

        assert [item.application_id for item in victim_records] == [
            victim_result.effect.effect_id
        ]
        assert [item.application_id for item in other_records] == [
            other_effect.effect_id
        ]
        assert all(item.character_id == "victim" for item in victim_records)
        assert all(
            item.character_id == "another-character"
            for item in other_records
        )
    finally:
        store.close()


def test_prov_015_legacy_application_without_provenance_remains_incomplete():
    store = SQLiteCharacterStateStore()
    try:
        effect = CharacterStateEffect(
            effect_id="legacy-effect", consequence_id="legacy-consequence",
            character_id="legacy-character", state_key="trust",
            operation=EffectOperation.ADD, value=0.1, created_at=NOW,
        )
        state = CharacterState("legacy-character", {"trust": 0.6}, {})
        store._connection.execute(
            "INSERT INTO applied_character_effects VALUES (?, ?, ?)",
            (effect.effect_id, effect.character_id, store._canonical_json(effect.to_record())),
        )
        store._connection.execute(
            "INSERT INTO character_states VALUES (?, ?)",
            (state.character_id, store._canonical_json(state.to_record())),
        )
        assert store.get_state_application_provenance(effect.effect_id) is None
        assert store.verify_state_application_result(effect.effect_id) is False
    finally:
        store.close()


def test_prov_016_failed_validation_leaves_no_partial_provenance_record():
    store = SQLiteCharacterStateStore()
    try:
        effect, initial, updated, _, _, consequence_id = seed_chain(store, "A")
        _, _, _, event_b, _, _ = seed_chain(store, "B")
        store._connection.execute(
            "UPDATE consequences SET source_event_id = ? WHERE consequence_id = ?",
            (event_b, consequence_id),
        )
        with pytest.raises(InvalidProvenanceChainError):
            store.apply_effect_once(effect, initial, updated, require_provenance=True)
        assert table_count(store, "applied_character_effects") == 0
        assert table_count(store, "character_states") == 0
        assert table_count(store, "state_application_provenance") == 0
    finally:
        store.close()


def test_provenance_domain_rejects_malformed_fingerprints():
    with pytest.raises(ValueError, match="SHA-256"):
        StateApplicationProvenance(
            application_id="e1", character_id="c1", effect_id="e1",
            consequence_id="c1", source_trace_id="t1", source_event_id="w1",
            applied_at=NOW, previous_state_fingerprint="bad",
            resulting_state_fingerprint="0" * 64,
        )
