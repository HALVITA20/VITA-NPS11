
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from vita_nps11.domain.events import (
    EventParticipant,
    ParticipantRole,
    WorldEvent,
)
from vita_nps11.storage.sqlite_store import (
    DuplicateEventError,
    SQLiteStore,
)


# Sentinel distinguishes omitted argument from explicitly supplied None.
_DEFAULT_PARTICIPANTS = object()


class WorldEventStoreTests(unittest.TestCase):

    def make_event(
        self,
        event_id="EVT-001",
        description="A betrayal occurred.",
        participants=_DEFAULT_PARTICIPANTS,
    ):
        if participants is _DEFAULT_PARTICIPANTS:
            participants = (
                EventParticipant("victim", ParticipantRole.VICTIM),
                EventParticipant("traitor", ParticipantRole.PERPETRATOR),
                EventParticipant("witness", ParticipantRole.WITNESS),
            )

        return WorldEvent(
            event_id=event_id,
            event_type="betrayal",
            occurred_at=datetime(
                2026, 11, 28, 12, tzinfo=timezone.utc
            ),
            description=description,
            participants=participants,
        )

    def test_append_and_read(self):
        with SQLiteStore() as store:
            self.assertTrue(store.append_event(self.make_event()))
            self.assertEqual(
                store.get_event("EVT-001"),
                self.make_event(),
            )

    def test_identical_append_is_idempotent(self):
        with SQLiteStore() as store:
            event = self.make_event()

            self.assertTrue(store.append_event(event))
            self.assertFalse(store.append_event(event))
            self.assertEqual(len(store.all_events()), 1)

    def test_conflicting_event_id_is_rejected(self):
        with SQLiteStore() as store:
            store.append_event(self.make_event())

            with self.assertRaises(DuplicateEventError):
                store.append_event(
                    self.make_event(description="Changed history.")
                )

    def test_event_chain_verifies(self):
        with SQLiteStore() as store:
            store.append_event(self.make_event("EVT-001"))
            store.append_event(self.make_event("EVT-002"))

            self.assertTrue(store.verify_event_chain())

    def test_participant_query_is_not_memory(self):
        with SQLiteStore() as store:
            store.append_event(self.make_event())

            self.assertEqual(
                len(store.events_for_character("victim")),
                1,
            )
            self.assertEqual(
                store.events_for_character("outsider"),
                (),
            )

    def test_timezone_is_required(self):
        with self.assertRaises(ValueError):
            WorldEvent(
                event_id="bad",
                event_type="test",
                occurred_at=datetime(2026, 11, 28, 12),
                description="No timezone",
            )

    def test_occurred_at_must_be_datetime(self):
        with self.assertRaises(TypeError):
            WorldEvent(
                event_id="bad",
                event_type="test",
                occurred_at="2026-11-28T12:00:00Z",
                description="Invalid timestamp",
            )

    def test_duplicate_participant_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_event(
                event_id="bad",
                participants=(
                    EventParticipant("x", ParticipantRole.VICTIM),
                    EventParticipant("x", ParticipantRole.WITNESS),
                ),
            )

    def test_persistence_survives_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "world.sqlite3"

            with SQLiteStore(path) as store:
                store.append_event(self.make_event())

            with SQLiteStore(path) as reopened:
                self.assertEqual(len(reopened.all_events()), 1)
                self.assertTrue(reopened.verify_event_chain())

    def test_participants_must_be_a_tuple(self):
        invalid_containers = (
            [],
            ["participant"],
            "participant",
            {"participant"},
            None,
            42,
            {},
        )

        for value in invalid_containers:
            with self.subTest(value=repr(value)):
                with self.assertRaises(TypeError):
                    self.make_event(participants=value)

    def test_participants_must_contain_event_participant_objects(self):
        invalid_members = (
            None,
            "participant",
            42,
            0.5,
            True,
            {},
            [],
            object(),
        )

        for value in invalid_members:
            with self.subTest(value=repr(value)):
                with self.assertRaises(TypeError):
                    self.make_event(participants=(value,))

    def test_empty_participants_tuple_is_valid(self):
        event = self.make_event(participants=())

        self.assertEqual(event.participants, ())

    def test_event_participant_character_id_must_be_string(self):
        invalid_values = (
            None,
            42,
            0.5,
            True,
            False,
            [],
            {},
            object(),
        )

        for value in invalid_values:
            with self.subTest(value=repr(value)):
                with self.assertRaises(TypeError):
                    EventParticipant(
                        value,
                        ParticipantRole.WITNESS,
                    )

    def test_event_participant_character_id_must_not_be_blank(self):
        invalid_values = ("", " ", "   ", "\t", "\n")

        for value in invalid_values:
            with self.subTest(value=repr(value)):
                with self.assertRaises(ValueError):
                    EventParticipant(
                        value,
                        ParticipantRole.WITNESS,
                    )

    def test_event_participant_role_must_be_enum(self):
        with self.assertRaises(TypeError):
            EventParticipant("character-1", "witness")


if __name__ == "__main__":
    unittest.main()
