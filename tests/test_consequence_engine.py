
import unittest
from datetime import datetime, timedelta, timezone

from vita_nps11.consequence_engine import (
    ConsequenceEngine,
    ConsequencePolicy,
    ConsequenceProposal,
    ConsequenceRejectedError,
    UnknownSourceTraceError,
)
from vita_nps11.domain.events import (
    EventParticipant,
    ParticipantRole,
    WorldEvent,
)
from vita_nps11.domain.perception import (
    PerceptionRecord,
    PerceptionSource,
)
from vita_nps11.storage.sqlite_store import SQLiteStore


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


class TestConsequenceEngine(unittest.TestCase):
    def setUp(self):
        self.store = SQLiteStore()
        self.engine = ConsequenceEngine(self.store)

        event = WorldEvent(
            event_id="EVT-BETRAYAL",
            event_type="betrayal",
            occurred_at=NOW,
            description="A trusted companion betrayed the character.",
            participants=(
                EventParticipant(
                    "victim",
                    ParticipantRole.VICTIM,
                ),
                EventParticipant(
                    "traitor",
                    ParticipantRole.PERPETRATOR,
                ),
            ),
        )

        self.store.append_event(event)

        self.trace = PerceptionRecord(
            trace_id="TRACE-BETRAYAL",
            character_id="victim",
            event_id="EVT-BETRAYAL",
            source=PerceptionSource.DIRECT,
            summary="The character personally experienced betrayal.",
            observed_at=NOW,
            salience=0.9,
            confidence=0.95,
            context_tags=("betrayal", "trust"),
            subject_character_id="traitor",
        )

        self.store.add_memory_trace(
            self.trace,
            role_weight=1.0,
            source_weight=1.0,
        )

        self.proposal = ConsequenceProposal(
            consequence_id="CONSEQ-001",
            character_id="victim",
            source_trace_id="TRACE-BETRAYAL",
            consequence_type="relationship_change",
            description="Trust toward the traitor has been damaged.",
            created_at=NOW + timedelta(minutes=1),
            strength=0.8,
            target_character_id="traitor",
        )

    def tearDown(self):
        self.store.close()

    def test_valid_proposal_creates_consequence(self):
        result = self.engine.submit(self.proposal)

        self.assertTrue(result)

        consequences = self.store.consequences_for_character(
            "victim"
        )

        self.assertEqual(len(consequences), 1)
        self.assertEqual(
            consequences[0].consequence_id,
            "CONSEQ-001",
        )

    def test_source_event_is_taken_from_memory_trace(self):
        self.engine.submit(self.proposal)

        consequences = self.store.consequences_for_character(
            "victim"
        )

        self.assertEqual(
            consequences[0].source_event_id,
            "EVT-BETRAYAL",
        )

    def test_unknown_source_trace_is_rejected(self):
        invalid = ConsequenceProposal(
            consequence_id="CONSEQ-UNKNOWN",
            character_id="victim",
            source_trace_id="TRACE-UNKNOWN",
            consequence_type="relationship_change",
            description="This consequence has no valid source.",
            created_at=NOW + timedelta(minutes=1),
        )

        with self.assertRaises(UnknownSourceTraceError):
            self.engine.submit(invalid)

    def test_source_trace_from_another_character_is_rejected(self):
        invalid = ConsequenceProposal(
            consequence_id="CONSEQ-WRONG-CHARACTER",
            character_id="traitor",
            source_trace_id="TRACE-BETRAYAL",
            consequence_type="relationship_change",
            description="Invalid character ownership.",
            created_at=NOW + timedelta(minutes=1),
        )

        with self.assertRaises(UnknownSourceTraceError):
            self.engine.submit(invalid)

    def test_low_salience_is_rejected(self):
        strict_engine = ConsequenceEngine(
            self.store,
            ConsequencePolicy(min_salience=0.95),
        )

        with self.assertRaises(ConsequenceRejectedError):
            strict_engine.submit(self.proposal)

    def test_low_confidence_is_rejected(self):
        strict_engine = ConsequenceEngine(
            self.store,
            ConsequencePolicy(min_confidence=0.99),
        )

        with self.assertRaises(ConsequenceRejectedError):
            strict_engine.submit(self.proposal)

    def test_consequence_cannot_predate_source_experience(self):
        invalid = ConsequenceProposal(
            consequence_id="CONSEQ-PAST",
            character_id="victim",
            source_trace_id="TRACE-BETRAYAL",
            consequence_type="relationship_change",
            description="This consequence predates its source.",
            created_at=NOW - timedelta(seconds=1),
        )

        with self.assertRaises(ConsequenceRejectedError):
            self.engine.submit(invalid)

    def test_identical_proposal_is_idempotent(self):
        first = self.engine.submit(self.proposal)
        second = self.engine.submit(self.proposal)

        self.assertTrue(first)
        self.assertFalse(second)

        consequences = self.store.consequences_for_character(
            "victim"
        )

        self.assertEqual(len(consequences), 1)

    def test_rejected_proposal_does_not_create_consequence(self):
        strict_engine = ConsequenceEngine(
            self.store,
            ConsequencePolicy(min_salience=0.95),
        )

        with self.assertRaises(ConsequenceRejectedError):
            strict_engine.submit(self.proposal)

        consequences = self.store.consequences_for_character(
            "victim"
        )

        self.assertEqual(consequences, ())


if __name__ == "__main__":
    unittest.main()
