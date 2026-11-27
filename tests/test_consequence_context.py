
import unittest
from datetime import datetime, timedelta, timezone

from vita_nps11.consequence_context import (
    ConsequenceContextBuilder,
)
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
from vita_nps11.storage.sqlite_store import SQLiteStore


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


class TestConsequenceContext(unittest.TestCase):
    def setUp(self):
        self.store = SQLiteStore()
        self.builder = ConsequenceContextBuilder(self.store)

        event = WorldEvent(
            event_id="EVT-CONTEXT",
            event_type="social_interaction",
            occurred_at=NOW,
            description="A social interaction involving several characters.",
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

        trace = PerceptionRecord(
            trace_id="TRACE-CONTEXT",
            character_id="victim",
            event_id="EVT-CONTEXT",
            source=PerceptionSource.DIRECT,
            summary="The character experienced a significant interaction.",
            observed_at=NOW,
            salience=0.9,
            confidence=0.95,
            context_tags=("social", "trust"),
            subject_character_id="traitor",
        )

        self.store.add_memory_trace(
            trace,
            role_weight=1.0,
            source_weight=1.0,
        )

        self._add_consequence(
            consequence_id="CONSEQ-GENERAL",
            consequence_type="trust_shift",
            description="The character became more cautious.",
            created_at=NOW + timedelta(minutes=10),
        )

        self._add_consequence(
            consequence_id="CONSEQ-TRAITOR",
            consequence_type="relationship_change",
            description="Trust toward the traitor was damaged.",
            created_at=NOW + timedelta(minutes=20),
            target_character_id="traitor",
        )

        self._add_consequence(
            consequence_id="CONSEQ-OTHER",
            consequence_type="relationship_change",
            description="A separate relationship was affected.",
            created_at=NOW + timedelta(minutes=25),
            target_character_id="stranger",
        )

        self._add_consequence(
            consequence_id="CONSEQ-PROMISE",
            consequence_type="commitment",
            description="The character made a promise.",
            created_at=NOW + timedelta(minutes=30),
        )

    def _add_consequence(
        self,
        *,
        consequence_id,
        consequence_type,
        description,
        created_at,
        target_character_id=None,
    ):
        record = ConsequenceRecord(
            consequence_id=consequence_id,
            character_id="victim",
            source_event_id="EVT-CONTEXT",
            source_trace_id="TRACE-CONTEXT",
            consequence_type=consequence_type,
            description=description,
            created_at=created_at,
            strength=0.8,
            target_character_id=target_character_id,
        )

        self.store.add_consequence(record)

    def tearDown(self):
        self.store.close()

    def test_build_returns_all_character_consequences(self):
        context = self.builder.build("victim")

        self.assertEqual(context.character_id, "victim")
        self.assertIsNone(context.target_character_id)
        self.assertEqual(context.consequence_count, 4)
        self.assertFalse(context.is_empty)

    def test_target_filter_includes_general_and_matching_consequences(self):
        context = self.builder.build(
            "victim",
            target_character_id="traitor",
        )

        ids = {
            item.consequence_id
            for item in context.consequences
        }

        self.assertEqual(
            ids,
            {
                "CONSEQ-GENERAL",
                "CONSEQ-TRAITOR",
                "CONSEQ-PROMISE",
            },
        )

        self.assertNotIn("CONSEQ-OTHER", ids)

    def test_target_filter_excludes_other_targets(self):
        context = self.builder.build(
            "victim",
            target_character_id="stranger",
        )

        ids = {
            item.consequence_id
            for item in context.consequences
        }

        self.assertIn("CONSEQ-GENERAL", ids)
        self.assertIn("CONSEQ-OTHER", ids)
        self.assertNotIn("CONSEQ-TRAITOR", ids)

    def test_consequence_type_filter(self):
        context = self.builder.build(
            "victim",
            consequence_types=("commitment",),
        )

        self.assertEqual(context.consequence_count, 1)
        self.assertEqual(
            context.consequences[0].consequence_id,
            "CONSEQ-PROMISE",
        )

    def test_combined_target_and_type_filters(self):
        context = self.builder.build(
            "victim",
            target_character_id="traitor",
            consequence_types=("relationship_change",),
        )

        self.assertEqual(context.consequence_count, 1)
        self.assertEqual(
            context.consequences[0].consequence_id,
            "CONSEQ-TRAITOR",
        )

    def test_limit_keeps_most_recent_matching_consequences(self):
        context = self.builder.build(
            "victim",
            limit=2,
        )

        ids = [
            item.consequence_id
            for item in context.consequences
        ]

        self.assertEqual(
            ids,
            [
                "CONSEQ-OTHER",
                "CONSEQ-PROMISE",
            ],
        )

    def test_results_are_ordered_chronologically(self):
        context = self.builder.build("victim")

        timestamps = [
            item.created_at
            for item in context.consequences
        ]

        self.assertEqual(timestamps, sorted(timestamps))

    def test_unknown_character_returns_empty_context(self):
        context = self.builder.build("unknown-character")

        self.assertTrue(context.is_empty)
        self.assertEqual(context.consequence_count, 0)
        self.assertEqual(context.consequences, ())

    def test_empty_character_id_is_rejected(self):
        with self.assertRaises(ValueError):
            self.builder.build("")

    def test_invalid_target_id_is_rejected(self):
        with self.assertRaises(ValueError):
            self.builder.build(
                "victim",
                target_character_id=" ",
            )

    def test_empty_consequence_type_filter_is_rejected(self):
        with self.assertRaises(ValueError):
            self.builder.build(
                "victim",
                consequence_types=(),
            )

    def test_invalid_consequence_type_is_rejected(self):
        with self.assertRaises(ValueError):
            self.builder.build(
                "victim",
                consequence_types=("commitment", ""),
            )

    def test_non_tuple_consequence_types_are_rejected(self):
        with self.assertRaises(TypeError):
            self.builder.build(
                "victim",
                consequence_types=["commitment"],
            )

    def test_zero_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            self.builder.build("victim", limit=0)

    def test_non_integer_limit_is_rejected(self):
        with self.assertRaises(TypeError):
            self.builder.build("victim", limit=1.5)


if __name__ == "__main__":
    unittest.main()
