
import math
import unittest
from datetime import datetime, timedelta, timezone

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
    InvalidConsequenceError,
    SQLiteStore,
)


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


class SQLiteMemoryWeightValidationTests(unittest.TestCase):
    def setUp(self):
        self.store = SQLiteStore()

        event = WorldEvent(
            event_id="EVT-WEIGHT-TEST",
            event_type="test",
            occurred_at=NOW,
            description="Memory weight validation event.",
            participants=(
                EventParticipant(
                    "character-1",
                    ParticipantRole.WITNESS,
                ),
            ),
        )
        self.store.append_event(event)

    def tearDown(self):
        self.store.close()

    def make_record(self):
        return PerceptionRecord(
            trace_id="TRACE-WEIGHT-TEST",
            character_id="character-1",
            event_id="EVT-WEIGHT-TEST",
            source=PerceptionSource.WITNESSED,
            summary="A witnessed event.",
            observed_at=NOW,
            salience=0.8,
            confidence=0.9,
            context_tags=("test",),
            subject_character_id=None,
        )

    def assert_weight_rejected(self, weight, expected_error, field):
        record = self.make_record()

        weights = {
            "role_weight": 0.5,
            "source_weight": 0.5,
        }
        weights[field] = weight

        with self.assertRaises(expected_error):
            self.store.add_memory_trace(record, **weights)

        self.assertEqual(
            self.store.traces_for_character("character-1"),
            (),
        )

    def test_boolean_role_weight_is_rejected(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assert_weight_rejected(
                    value,
                    TypeError,
                    "role_weight",
                )

    def test_boolean_source_weight_is_rejected(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assert_weight_rejected(
                    value,
                    TypeError,
                    "source_weight",
                )

    def test_non_numeric_role_weight_is_rejected(self):
        for value in ("0.5", None, object()):
            with self.subTest(value=repr(value)):
                self.assert_weight_rejected(
                    value,
                    TypeError,
                    "role_weight",
                )

    def test_non_numeric_source_weight_is_rejected(self):
        for value in ("0.5", None, object()):
            with self.subTest(value=repr(value)):
                self.assert_weight_rejected(
                    value,
                    TypeError,
                    "source_weight",
                )

    def test_non_finite_role_weight_is_rejected(self):
        for value in (math.nan, math.inf, -math.inf):
            with self.subTest(value=value):
                self.assert_weight_rejected(
                    value,
                    ValueError,
                    "role_weight",
                )

    def test_non_finite_source_weight_is_rejected(self):
        for value in (math.nan, math.inf, -math.inf):
            with self.subTest(value=value):
                self.assert_weight_rejected(
                    value,
                    ValueError,
                    "source_weight",
                )

    def test_out_of_range_role_weight_is_rejected(self):
        for value in (-0.01, 1.01):
            with self.subTest(value=value):
                self.assert_weight_rejected(
                    value,
                    ValueError,
                    "role_weight",
                )

    def test_out_of_range_source_weight_is_rejected(self):
        for value in (-0.01, 1.01):
            with self.subTest(value=value):
                self.assert_weight_rejected(
                    value,
                    ValueError,
                    "source_weight",
                )

    def test_boundary_weights_are_accepted(self):
        record = self.make_record()

        self.assertTrue(
            self.store.add_memory_trace(
                record,
                role_weight=0.0,
                source_weight=1.0,
            )
        )

        traces = self.store.traces_for_character("character-1")

        self.assertEqual(len(traces), 1)
        self.assertEqual(traces[0].role_weight, 0.0)
        self.assertEqual(traces[0].source_weight, 1.0)

    def test_valid_integer_weights_are_accepted(self):
        record = self.make_record()

        self.assertTrue(
            self.store.add_memory_trace(
                record,
                role_weight=1,
                source_weight=0,
            )
        )

        traces = self.store.traces_for_character("character-1")

        self.assertEqual(len(traces), 1)
        self.assertEqual(traces[0].role_weight, 1.0)
        self.assertEqual(traces[0].source_weight, 0.0)


class SQLiteConsequenceChronologyTests(unittest.TestCase):
    def setUp(self):
        self.store = SQLiteStore()

        event = WorldEvent(
            event_id="EVT-CONSEQUENCE-TEST",
            event_type="test",
            occurred_at=NOW,
            description="Consequence chronology test event.",
            participants=(
                EventParticipant(
                    "character-1",
                    ParticipantRole.WITNESS,
                ),
            ),
        )
        self.store.append_event(event)

        self.trace = PerceptionRecord(
            trace_id="TRACE-CONSEQUENCE-TEST",
            character_id="character-1",
            event_id="EVT-CONSEQUENCE-TEST",
            source=PerceptionSource.WITNESSED,
            summary="The character witnessed an event.",
            observed_at=NOW,
            salience=0.8,
            confidence=0.9,
            context_tags=("test",),
            subject_character_id=None,
        )

        self.store.add_memory_trace(
            self.trace,
            role_weight=0.75,
            source_weight=0.9,
        )

    def tearDown(self):
        self.store.close()

    def make_consequence(
        self,
        consequence_id="CONSEQ-TEST",
        created_at=None,
    ):
        return ConsequenceRecord(
            consequence_id=consequence_id,
            character_id="character-1",
            source_event_id="EVT-CONSEQUENCE-TEST",
            source_trace_id="TRACE-CONSEQUENCE-TEST",
            consequence_type="relationship_change",
            description="A consequence of the witnessed event.",
            created_at=(
                created_at
                if created_at is not None
                else NOW + timedelta(seconds=1)
            ),
            strength=0.8,
            target_character_id=None,
        )

    def test_consequence_after_perception_is_accepted(self):
        record = self.make_consequence(
            created_at=NOW + timedelta(seconds=1),
        )

        self.assertTrue(self.store.add_consequence(record))

        stored = self.store.consequences_for_character("character-1")

        self.assertEqual(len(stored), 1)
        self.assertEqual(
            stored[0].consequence_id,
            record.consequence_id,
        )

    def test_consequence_at_same_time_as_perception_is_accepted(self):
        record = self.make_consequence(
            created_at=NOW,
        )

        self.assertTrue(self.store.add_consequence(record))

        stored = self.store.consequences_for_character("character-1")

        self.assertEqual(len(stored), 1)
        self.assertEqual(stored[0].created_at, NOW)

    def test_consequence_one_second_before_perception_is_rejected(self):
        record = self.make_consequence(
            created_at=NOW - timedelta(seconds=1),
        )

        with self.assertRaises(InvalidConsequenceError):
            self.store.add_consequence(record)

        self.assertEqual(
            self.store.consequences_for_character("character-1"),
            (),
        )

    def test_earlier_absolute_instant_with_different_utc_offset_is_rejected(self):
        plus_three = timezone(timedelta(hours=3))

        # 11:59:59 UTC: one second before NOW (12:00:00 UTC).
        earlier_instant = datetime(
            2026,
            11,
            28,
            14,
            59,
            59,
            tzinfo=plus_three,
        )

        record = self.make_consequence(
            created_at=earlier_instant,
        )

        with self.assertRaises(InvalidConsequenceError):
            self.store.add_consequence(record)

        self.assertEqual(
            self.store.consequences_for_character("character-1"),
            (),
        )

    def test_later_absolute_instant_with_different_utc_offset_is_accepted(self):
        plus_three = timezone(timedelta(hours=3))

        # 12:00:01 UTC: one second after NOW (12:00:00 UTC).
        later_instant = datetime(
            2026,
            11,
            28,
            15,
            0,
            1,
            tzinfo=plus_three,
        )

        record = self.make_consequence(
            created_at=later_instant,
        )

        self.assertTrue(self.store.add_consequence(record))

        stored = self.store.consequences_for_character("character-1")

        self.assertEqual(len(stored), 1)
        self.assertEqual(
            stored[0].created_at,
            later_instant,
        )

    def test_valid_consequence_can_be_saved_after_rejected_consequence(self):
        invalid = self.make_consequence(
            consequence_id="CONSEQ-INVALID",
            created_at=NOW - timedelta(seconds=1),
        )

        with self.assertRaises(InvalidConsequenceError):
            self.store.add_consequence(invalid)

        valid = self.make_consequence(
            consequence_id="CONSEQ-VALID",
            created_at=NOW + timedelta(seconds=1),
        )

        self.assertTrue(self.store.add_consequence(valid))

        stored = self.store.consequences_for_character("character-1")

        self.assertEqual(len(stored), 1)
        self.assertEqual(
            stored[0].consequence_id,
            "CONSEQ-VALID",
        )


if __name__ == "__main__":
    unittest.main()
