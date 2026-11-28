
import unittest
from datetime import datetime, timezone
from math import inf, nan

from vita_nps11.domain.consequences import ConsequenceRecord


NOW = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)


def make_consequence(**overrides):
    data = {
        "consequence_id": "CON-001",
        "character_id": "victim",
        "source_event_id": "EVT-BETRAYAL",
        "source_trace_id": "TRACE-VICTIM-001",
        "consequence_type": "relationship_change",
        "description": (
            "The character became less willing to trust the traitor."
        ),
        "created_at": NOW,
        "strength": 0.8,
        "target_character_id": "traitor",
    }
    data.update(overrides)
    return ConsequenceRecord(**data)


class ConsequenceRecordTests(unittest.TestCase):

    def test_valid_consequence_can_be_created(self):
        consequence = make_consequence()

        self.assertEqual(consequence.character_id, "victim")
        self.assertEqual(consequence.target_character_id, "traitor")
        self.assertEqual(consequence.strength, 0.8)

    def test_consequence_is_immutable(self):
        consequence = make_consequence()

        with self.assertRaises(AttributeError):
            consequence.strength = 0.1

    def test_required_fields_cannot_be_empty(self):
        required_fields = (
            "consequence_id",
            "character_id",
            "source_event_id",
            "source_trace_id",
            "consequence_type",
            "description",
        )

        for field in required_fields:
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    make_consequence(**{field: " "})

    def test_required_fields_must_be_strings(self):
        required_fields = (
            "consequence_id",
            "character_id",
            "source_event_id",
            "source_trace_id",
            "consequence_type",
            "description",
        )

        for field in required_fields:
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    make_consequence(**{field: 123})

    def test_strength_boundaries_are_valid(self):
        for value in (0, 0.0, 1, 1.0):
            with self.subTest(value=value):
                consequence = make_consequence(strength=value)
                self.assertEqual(consequence.strength, value)

    def test_strength_outside_range_is_rejected(self):
        for value in (-0.001, -1, 1.001, 2):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    make_consequence(strength=value)

    def test_nan_is_rejected(self):
        with self.assertRaises(ValueError):
            make_consequence(strength=nan)

    def test_positive_and_negative_infinity_are_rejected(self):
        for value in (inf, -inf):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    make_consequence(strength=value)

    def test_boolean_strength_is_rejected(self):
        for value in (True, False):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    make_consequence(strength=value)

    def test_non_numeric_strength_is_rejected(self):
        for value in ("0.8", None, object()):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    make_consequence(strength=value)

    def test_created_at_must_be_datetime(self):
        for value in ("2026-11-28T12:00:00+00:00", None, 123):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    make_consequence(created_at=value)

    def test_created_at_must_be_timezone_aware(self):
        with self.assertRaises(ValueError):
            make_consequence(
                created_at=datetime(2026, 11, 28, 12)
            )

    def test_target_character_is_optional(self):
        consequence = make_consequence(target_character_id=None)

        self.assertIsNone(consequence.target_character_id)

    def test_target_character_must_be_non_empty_string(self):
        for value in ("", " ", 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    make_consequence(target_character_id=value)

    def test_record_serialization_round_trip(self):
        original = make_consequence()
        restored = ConsequenceRecord.from_record(
            original.to_record()
        )

        self.assertEqual(restored, original)


if __name__ == "__main__":
    unittest.main()
