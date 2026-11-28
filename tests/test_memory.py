
import unittest
from datetime import datetime, timedelta, timezone

from vita_nps11.domain.events import EventParticipant, ParticipantRole, WorldEvent
from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource
from vita_nps11.memory.engine import MemoryEngine
from vita_nps11.memory.scoring import MemoryPolicy, score_memory
from vita_nps11.storage.sqlite_store import InvalidPerceptionError, SQLiteStore


NOW = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)


class MemoryEngineTests(unittest.TestCase):
    def setUp(self):
        self.store = SQLiteStore()
        self.event = WorldEvent(
            event_id="EVT-BETRAYAL",
            event_type="betrayal",
            occurred_at=NOW - timedelta(days=1),
            description="Objective world record: an ally betrayed another ally.",
            participants=(
                EventParticipant("victim", ParticipantRole.VICTIM),
                EventParticipant("traitor", ParticipantRole.PERPETRATOR),
                EventParticipant("witness", ParticipantRole.WITNESS),
            ),
        )
        self.store.append_event(self.event)
        self.engine = MemoryEngine(self.store)

    def tearDown(self):
        self.store.close()

    def make_trace(self, trace_id, character, source, summary, subject="traitor"):
        return PerceptionRecord(
            trace_id=trace_id,
            character_id=character,
            event_id=self.event.event_id,
            source=source,
            summary=summary,
            observed_at=NOW - timedelta(days=1),
            salience=0.9,
            confidence=0.95,
            context_tags=("betrayal", "trust"),
            subject_character_id=subject,
        )

    def test_victim_and_witness_store_distinct_perspectives(self):
        self.engine.remember(self.make_trace(
            "T-VICTIM", "victim", PerceptionSource.DIRECT,
            "I was betrayed by the person I trusted."
        ))
        self.engine.remember(self.make_trace(
            "T-WITNESS", "witness", PerceptionSource.WITNESSED,
            "I saw the traitor abandon the victim."
        ))
        victim = self.engine.recall("victim", now=NOW)[0].trace.summary
        witness = self.engine.recall("witness", now=NOW)[0].trace.summary
        self.assertNotEqual(victim, witness)

    def test_nonparticipant_cannot_claim_direct_observation(self):
        record = self.make_trace(
            "T-OUTSIDER", "outsider", PerceptionSource.DIRECT,
            "I saw everything."
        )
        with self.assertRaises(InvalidPerceptionError):
            self.engine.remember(record)

    def test_testimony_can_reach_nonparticipant(self):
        record = self.make_trace(
            "T-RUMOR", "outsider", PerceptionSource.TESTIMONY,
            "Someone told me the traitor abandoned the victim."
        )
        self.assertTrue(self.engine.remember(record))
        recalled = self.engine.recall("outsider", now=NOW)
        self.assertEqual(len(recalled), 1)
        self.assertEqual(recalled[0].trace.source, PerceptionSource.TESTIMONY)
        self.assertGreater(recalled[0].score.final_score, 0.0)

    def test_memory_is_not_deleted_by_decay(self):
        self.engine.remember(self.make_trace(
            "T-OLD", "victim", PerceptionSource.DIRECT,
            "An old but important betrayal."
        ))
        far_future = NOW + timedelta(days=3650)
        recalled = self.engine.recall("victim", now=far_future)
        self.assertEqual(len(recalled), 1)
        self.assertGreaterEqual(recalled[0].score.final_score, 0.0)

    def test_half_life_halves_temporal_component(self):
        policy = MemoryPolicy(half_life_days=10)
        result = score_memory(
            observed_at=NOW,
            now=NOW + timedelta(days=10),
            salience=1.0,
            confidence=1.0,
            role_weight=1.0,
            source_weight=1.0,
            memory_tags=(),
            query_tags=(),
            policy=policy,
        )
        self.assertAlmostEqual(result.temporal_decay, 0.5, places=8)

    def test_context_match_ranks_above_mismatch(self):
        base = self.make_trace(
            "T-CONTEXT", "victim", PerceptionSource.DIRECT,
            "Betrayal during a battle."
        )
        record = PerceptionRecord(
            trace_id=base.trace_id,
            character_id=base.character_id,
            event_id=base.event_id,
            source=base.source,
            summary=base.summary,
            observed_at=base.observed_at,
            salience=base.salience,
            confidence=base.confidence,
            context_tags=("battle", "betrayal"),
            subject_character_id=base.subject_character_id,
        )
        self.engine.remember(record)
        match = self.engine.recall("victim", now=NOW, context_tags=("battle",))[0]
        mismatch = self.engine.recall("victim", now=NOW, context_tags=("festival",))[0]
        self.assertGreater(match.score.final_score, mismatch.score.final_score)

    def test_trace_is_idempotent(self):
        record = self.make_trace(
            "T-IDEMPOTENT", "victim", PerceptionSource.DIRECT,
            "I remember the betrayal."
        )
        self.assertTrue(self.engine.remember(record))
        self.assertFalse(self.engine.remember(record))

    def test_trace_id_cannot_be_reused_with_changed_context(self):
        record = self.make_trace(
            "T-IMMUTABLE", "victim", PerceptionSource.DIRECT,
            "I remember the betrayal."
        )
        self.engine.remember(record)
        changed = PerceptionRecord(
            trace_id=record.trace_id,
            character_id=record.character_id,
            event_id=record.event_id,
            source=record.source,
            summary=record.summary,
            observed_at=record.observed_at,
            salience=record.salience,
            confidence=record.confidence,
            context_tags=("different-context",),
            subject_character_id=record.subject_character_id,
        )
        from vita_nps11.storage.sqlite_store import DuplicateTraceError
        with self.assertRaises(DuplicateTraceError):
            self.engine.remember(changed)

    def test_memory_trace_survives_database_reopen(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.sqlite3"
            record = self.make_trace(
                "T-PERSIST", "victim", PerceptionSource.DIRECT,
                "The betrayal remained part of my experience."
            )
            self.engine.remember(record)
            self.store.close()
            # Reopen the original in-memory store is not meaningful; this test
            # uses a dedicated persistent store and writes the event first.
            persistent = SQLiteStore(path)
            persistent.append_event(self.event)
            engine = MemoryEngine(persistent)
            engine.remember(record)
            persistent.close()
            persistent = SQLiteStore(path)
            loaded = MemoryEngine(persistent).recall("victim", now=NOW)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].trace.trace_id, "T-PERSIST")
            persistent.close()

    def test_missing_world_event_is_rejected(self):
        record = PerceptionRecord(
            trace_id="T-MISSING",
            character_id="victim",
            event_id="NO-SUCH-EVENT",
            source=PerceptionSource.DIRECT,
            summary="Unknown event",
            observed_at=NOW,
        )
        with self.assertRaises(KeyError):
            self.engine.remember(record)

    def test_invalid_policy_type_is_rejected(self):
        with self.assertRaises(TypeError):
            MemoryEngine(self.store, policy=object())

    def test_none_policy_uses_default_policy(self):
        engine = MemoryEngine(self.store, policy=None)
        self.assertIsInstance(engine.policy, MemoryPolicy)

    def test_remember_rejects_non_perception_record(self):
        with self.assertRaises(TypeError):
            self.engine.remember(object())

    def test_recall_rejects_empty_or_invalid_character_id(self):
        for character_id in ("", "   ", None, 42):
            with self.subTest(character_id=character_id):
                with self.assertRaises(ValueError):
                    self.engine.recall(character_id, now=NOW)

    def test_recall_rejects_non_datetime_now(self):
        for invalid_now in (None, "2026-11-28T12:00:00Z", 123):
            with self.subTest(now=invalid_now):
                with self.assertRaises(TypeError):
                    self.engine.recall("victim", now=invalid_now)

    def test_recall_rejects_naive_datetime_even_without_memories(self):
        naive_now = datetime(2026, 11, 28, 12)
        with self.assertRaises(ValueError):
            self.engine.recall("victim", now=naive_now)

    def test_recall_rejects_invalid_limit_types(self):
        for invalid_limit in (True, False, 1.5, "10", None):
            with self.subTest(limit=invalid_limit):
                with self.assertRaises(TypeError):
                    self.engine.recall(
                        "victim",
                        now=NOW,
                        limit=invalid_limit,
                    )

    def test_recall_rejects_limit_below_one(self):
        for invalid_limit in (0, -1):
            with self.subTest(limit=invalid_limit):
                with self.assertRaises(ValueError):
                    self.engine.recall(
                        "victim",
                        now=NOW,
                        limit=invalid_limit,
                    )

    def test_recall_rejects_non_tuple_context_tags(self):
        with self.assertRaises(TypeError):
            self.engine.recall(
                "victim",
                now=NOW,
                context_tags=["battle"],
            )

    def test_recall_rejects_non_string_context_tag(self):
        with self.assertRaises(TypeError):
            self.engine.recall(
                "victim",
                now=NOW,
                context_tags=("battle", 42),
            )

    def test_context_tags_are_normalized_before_scoring(self):
        record = self.make_trace(
            "T-NORMALIZED", "victim", PerceptionSource.DIRECT,
            "A memory associated with battle."
        )
        self.engine.remember(record)

        normalized = self.engine.recall(
            "victim",
            now=NOW,
            context_tags=(" BATTLE ", "battle", " "),
        )[0]
        canonical = self.engine.recall(
            "victim",
            now=NOW,
            context_tags=("battle",),
        )[0]

        self.assertEqual(
            normalized.score.final_score,
            canonical.score.final_score,
        )


if __name__ == "__main__":
    unittest.main()
