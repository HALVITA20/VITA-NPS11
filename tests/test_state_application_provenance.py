from datetime import datetime, timedelta, timezone

import pytest

from vita_nps11.character_experience_pipeline import CharacterExperiencePipeline
from vita_nps11.consequence_effect_resolver import (
    ConsequenceEffectResolver,
    ConsequenceEffectRule,
)
from vita_nps11.consequence_engine import ConsequenceProposal
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import EffectOperation
from vita_nps11.domain.events import EventParticipant, ParticipantRole, WorldEvent
from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource
from vita_nps11.domain.state_application_provenance import StateApplicationProvenance
from vita_nps11.storage.character_state_store import SQLiteCharacterStateStore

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


def test_pipeline_writes_complete_provenance_and_fingerprints():
    store = SQLiteCharacterStateStore()
    try:
        result = process(store)
        effect = result.effect
        provenance = store.get_state_application_provenance(effect.effect_id)
        assert isinstance(provenance, StateApplicationProvenance)
        assert provenance.application_id == effect.effect_id
        assert provenance.character_id == "victim"
        assert provenance.consequence_id == "PROV-CONSEQUENCE-1"
        assert provenance.source_trace_id == "PROV-TRACE-1"
        assert provenance.source_event_id == "PROV-EVENT-1"
        assert len(provenance.previous_state_fingerprint) == 64
        assert len(provenance.resulting_state_fingerprint) == 64
        assert store.verify_state_application_result(effect.effect_id, result.state)
    finally:
        store.close()


def test_provenance_survives_database_reopen(tmp_path):
    path = tmp_path / "provenance.sqlite"
    first = SQLiteCharacterStateStore(path)
    result = process(first)
    effect_id = result.effect.effect_id
    first.close()

    second = SQLiteCharacterStateStore(path)
    try:
        assert second.get_state_application_provenance(effect_id) is not None
        assert second.verify_state_application_result(effect_id, result.state)
        records = second.list_state_application_provenance("victim")
        assert [item.application_id for item in records] == [effect_id]
        assert second.list_state_application_provenance("someone-else") == []
    finally:
        second.close()


def test_legacy_unlinked_effect_does_not_receive_fabricated_provenance():
    from vita_nps11.domain.consequence_effects import CharacterStateEffect

    store = SQLiteCharacterStateStore()
    try:
        initial = CharacterState("legacy-character", {"trust": 0.5}, {})
        updated = CharacterState("legacy-character", {"trust": 0.6}, {})
        effect = CharacterStateEffect(
            effect_id="legacy-effect", consequence_id="missing-consequence",
            character_id="legacy-character", state_key="trust",
            operation=EffectOperation.ADD, value=0.1, created_at=NOW,
        )
        store.apply_effect_once(effect, initial, updated)
        assert store.get_state_application_provenance("legacy-effect") is None
    finally:
        store.close()


def test_missing_provenance_is_reported_as_unavailable():
    store = SQLiteCharacterStateStore()
    try:
        assert store.get_state_application_provenance("not-applied") is None
        assert store.verify_state_application_result("not-applied") is False
    finally:
        store.close()


def test_result_snapshot_tampering_is_detected():
    store = SQLiteCharacterStateStore()
    try:
        result = process(store)
        effect_id = result.effect.effect_id
        with store.transaction():
            store._connection.execute(
                "UPDATE state_application_provenance SET resulting_state_json = ? WHERE application_id = ?",
                ('{"character_id":"victim","relationships":{},"values":{}}', effect_id),
            )
        assert store.verify_state_application_result(effect_id) is False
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
