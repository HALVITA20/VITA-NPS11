
import unittest
from datetime import datetime, timezone
from math import inf, nan

from vita_nps11.domain.perception import (
    PerceptionRecord,
    PerceptionSource,
)


class PerceptionRecordTests(unittest.TestCase):
    def make_perception(self, **overrides):
        values = {
            "trace_id": "TRACE-001",
            "character_id": "CHAR-001",
            "event_id": "EVENT-001",
            "source": PerceptionSource.DIRECT,
            "summary": "The character witnessed a betrayal.",
            "observed_at": datetime(2026, 11, 28, 12, tzinfo=timezone.utc),
            "salience": 0.5,
            "confidence": 0.8,
            "context_tags": ("Social", "Conflict"),
        }
        values.update(overrides)
        return PerceptionRecord(**values)

    def test_valid_perception_is_created(self):
        perception = self.make_perception()

        self.assertEqual(perception.trace_id, "TRACE-001")
        self.assertEqual(perception.salience, 0.5)
        self.assertEqual(perception.confidence, 0.8)

    def test_numeric_boundaries_are_valid(self):
        for value in (0.0, 1.0, 0, 1):
            with self.subTest(value=value):
                perception = self.make_perception(
                    salience=value,
                    confidence=value,
                )
                self.assertEqual(perception.salience, value)
                self.assertEqual(perception.confidence, value)

    def test_nan_is_rejected(self):
        for field in ("salience", "confidence"):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    self.make_perception(**{field: nan})

    def test_positive_and_negative_infinity_are_rejected(self):
        for field in ("salience", "confidence"):
            for value in (inf, -inf):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        self.make_perception(**{field: value})

    def test_boolean_values_are_rejected(self):
        for field in ("salience", "confidence"):
            for value in (True, False):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(TypeError):
                        self.make_perception(**{field: value})

    def test_non_numeric_values_are_rejected(self):
        for field in ("salience", "confidence"):
            for value in ("0.5", None, object()):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(TypeError):
                        self.make_perception(**{field: value})

    def test_values_outside_allowed_range_are_rejected(self):
        for field in ("salience", "confidence"):
            for value in (-0.001, 1.001, -1, 2):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        self.make_perception(**{field: value})

    def test_naive_datetime_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_perception(
                observed_at=datetime(2026, 11, 28, 12)
            )

    def test_invalid_source_is_rejected(self):
        with self.assertRaises(TypeError):
            self.make_perception(source="direct")

    def test_context_tags_are_normalized(self):
        perception = self.make_perception(
            context_tags=(" Social ", "CONFLICT", "social", "")
        )
        self.assertEqual(
            perception.context_tags,
            ("conflict", "social"),
        )

    def test_context_tags_must_be_a_tuple(self):
        invalid_containers = (
            ["social", "conflict"],
            "social",
            {"social", "conflict"},
            None,
            42,
        )
        for value in invalid_containers:
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    self.make_perception(context_tags=value)

    def test_context_tags_reject_non_string_elements(self):
        invalid_values = (None, 42, 0.5, True, object())
        for value in invalid_values:
            with self.subTest(value=repr(value)):
                with self.assertRaises(TypeError):
                    self.make_perception(
                        context_tags=("social", value)
                    )

    def test_context_tags_allow_empty_tuple(self):
        perception = self.make_perception(context_tags=())
        self.assertEqual(perception.context_tags, ())

    def test_subject_character_id_can_be_none(self):
        perception = self.make_perception(subject_character_id=None)
        self.assertIsNone(perception.subject_character_id)

    def test_subject_character_id_accepts_non_empty_string(self):
        perception = self.make_perception(
            subject_character_id="CHAR-002"
        )
        self.assertEqual(
            perception.subject_character_id,
            "CHAR-002",
        )

    def test_subject_character_id_rejects_non_string_values(self):
        invalid_values = (42, 0.5, True, False, [], {}, object())
        for value in invalid_values:
            with self.subTest(value=repr(value)):
                with self.assertRaises(TypeError):
                    self.make_perception(subject_character_id=value)

    def test_subject_character_id_rejects_empty_strings(self):
        invalid_values = ("", " ", "   ", "\t", "\n")
        for value in invalid_values:
            with self.subTest(value=repr(value)):
                with self.assertRaises(ValueError):
                    self.make_perception(subject_character_id=value)

    def test_record_is_immutable(self):
        perception = self.make_perception()

        with self.assertRaises(AttributeError):
            perception.salience = 0.9


if __name__ == "__main__":
    unittest.main()
