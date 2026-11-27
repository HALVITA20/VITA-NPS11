
import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from vita_nps11.domain.consequences import ConsequenceRecord
from vita_nps11.domain.events import (
    EventParticipant,
    ParticipantRole,
    WorldEvent,
)
from vita_nps11.domain.perception import (
    PerceptionRecord,
    PerceptionSource,
)
from vita_nps11.storage.sqlite_store import (
    DuplicateConsequenceError,
    InvalidConsequenceError,
    MissingTraceError,
    SQLiteStore,
)


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


class TestConsequenceStorage(unittest.TestCase):
    def setUp(self):
        self.store = SQLiteStore()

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
            trace_id="TRACE-BETRAYAL-VICTIM",
            character_id="victim",
            event_id="EVT-BETRAYAL",
            source=PerceptionSource.DIRECT,
            summary="The character personally experienced a betrayal.",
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

        self.consequence = ConsequenceRecord(
            consequence_id="CONSEQ-BETRAYAL-001",
            character_id="victim",
            source_event_id="EVT-BETRAYAL",
            source_trace_id="TRACE-BETRAYAL-VICTIM",
            consequence_type="relationship_change",
            description="Trust toward the traitor has been damaged.",
            created_at=NOW,
            strength=0.8,
            target_character_id="traitor",
        )

    def tearDown(self):
        self.store.close()

    def test_save_and_load_consequence(self):
        saved = self.store.add_consequence(self.consequence)

        self.assertTrue(saved)

        consequences = self.store.consequences_for_character("victim")

        self.assertEqual(len(consequences), 1)
        self.assertEqual(consequences[0], self.consequence)

    def test_identical_consequence_is_idempotent(self):
        first_save = self.store.add_consequence(self.consequence)
        second_save = self.store.add_consequence(self.consequence)

        self.assertTrue(first_save)
        self.assertFalse(second_save)

        consequences = self.store.consequences_for_character("victim")
        self.assertEqual(len(consequences), 1)

    def test_conflicting_consequence_id_is_rejected(self):
        self.store.add_consequence(self.consequence)

        conflicting = replace(
            self.consequence,
            description="Different consequence content.",
        )

        with self.assertRaises(DuplicateConsequenceError):
            self.store.add_consequence(conflicting)

    def test_missing_source_trace_is_rejected(self):
        invalid = replace(
            self.consequence,
            source_trace_id="TRACE-DOES-NOT-EXIST",
        )

        with self.assertRaises(MissingTraceError):
            self.store.add_consequence(invalid)

    def test_consequence_character_must_match_source_trace(self):
        invalid = replace(
            self.consequence,
            character_id="traitor",
        )

        with self.assertRaises(InvalidConsequenceError):
            self.store.add_consequence(invalid)

    def test_consequence_event_must_match_source_trace(self):
        invalid = replace(
            self.consequence,
            source_event_id="EVT-OTHER",
        )

        with self.assertRaises(InvalidConsequenceError):
            self.store.add_consequence(invalid)

    def test_consequence_survives_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "consequences.db"

            first_store = SQLiteStore(database_path)

            event = WorldEvent(
                event_id="EVT-PERSISTENCE",
                event_type="betrayal",
                occurred_at=NOW,
                description="A betrayal used for persistence testing.",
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

            first_store.append_event(event)

            trace = replace(
                self.trace,
                trace_id="TRACE-PERSISTENCE",
                event_id="EVT-PERSISTENCE",
            )

            first_store.add_memory_trace(
                trace,
                role_weight=1.0,
                source_weight=1.0,
            )

            consequence = replace(
                self.consequence,
                consequence_id="CONSEQ-PERSISTENCE",
                source_event_id="EVT-PERSISTENCE",
                source_trace_id="TRACE-PERSISTENCE",
            )

            first_store.add_consequence(consequence)
            first_store.close()

            second_store = SQLiteStore(database_path)

            try:
                restored = second_store.consequences_for_character(
                    "victim"
                )

                self.assertEqual(len(restored), 1)
                self.assertEqual(restored[0], consequence)
            finally:
                second_store.close()

    def test_character_cannot_read_another_characters_consequences(self):
        self.store.add_consequence(self.consequence)

        victim_consequences = self.store.consequences_for_character(
            "victim"
        )
        traitor_consequences = self.store.consequences_for_character(
            "traitor"
        )

        self.assertEqual(len(victim_consequences), 1)
        self.assertEqual(traitor_consequences, ())


if __name__ == "__main__":
    unittest.main()
