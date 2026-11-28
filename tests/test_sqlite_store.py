
import math
import unittest
from datetime import datetime, timezone

from vita_nps11.domain.events import EventParticipant, ParticipantRole, WorldEvent
from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource
from vita_nps11.storage.sqlite_store import SQLiteStore


NOW = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)


class SQLiteMemoryWeightValidationTests(unittest.TestCase):
    def setUp(self):
        self.store = SQLiteStore()
        event = WorldEvent(
            event_id="EVT-WEIGHT-TEST",
            event_type="test",
            occurred_at=NOW,
            description="Memory weight validation event.",
            participants=(
                EventParticipant("character-1", ParticipantRole.WITNESS),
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


if __name__ == "__main__":
    unittest.main()
