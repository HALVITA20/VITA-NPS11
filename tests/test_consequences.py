import unittest
from datetime import datetime, timezone

from vita_nps11.domain.consequences import ConsequenceRecord


NOW = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)


def make_consequence(**overrides):
    data = {
        "consequence_id": "CON-001",
        "character_id": "victim",
        "source_event_id": "EVT-BETRAYAL",
        "source_trace_id": "TRACE-VICTIM-001",
        "consequence_type": "relationship_change",
        "description": "The character became less willing to trust the traitor.",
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
        with self.assertRaises(ValueError):
            make_consequence(character_id=" ")

    def test_strength_must_be_within_range(self):
        with self.assertRaises(ValueError):
            make_consequence(strength=1.5)

        with self.assertRaises(ValueError):
            make_consequence(strength=-0.1)

    def test_created_at_must_be_timezone_aware(self):
        with self.assertRaises(ValueError):
            make_consequence(
                created_at=datetime(2026, 11, 28, 12)
            )

    def test_target_character_is_optional(self):
        consequence = make_consequence(target_character_id=None)

        self.assertIsNone(consequence.target_character_id)

    def test_record_serialization_round_trip(self):
        original = make_consequence()

        restored = ConsequenceRecord.from_record(
            original.to_record()
        )

        self.assertEqual(restored, original)


if __name__ == "__main__":
    unittest.main()
