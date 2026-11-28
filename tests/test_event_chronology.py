
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from vita_nps11.domain.events import WorldEvent
from vita_nps11.storage.sqlite_store import (
    DuplicateEventError,
    EventChronologyError,
    SQLiteStore,
)


class EventChronologyTests(unittest.TestCase):
    BASE_TIME = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)

    def make_event(
        self,
        event_id: str,
        occurred_at: datetime,
        description: str | None = None,
    ) -> WorldEvent:
        return WorldEvent(
            event_id=event_id,
            event_type="test_event",
            occurred_at=occurred_at,
            description=description or f"Event {event_id}",
        )

    def test_chronological_events_are_accepted(self):
        with SQLiteStore() as store:
            first = self.make_event(
                "EVT-001",
                self.BASE_TIME,
            )
            second = self.make_event(
                "EVT-002",
                self.BASE_TIME + timedelta(minutes=5),
            )

            self.assertTrue(store.append_event(first))
            self.assertTrue(store.append_event(second))
            self.assertEqual(len(store.all_events()), 2)
            self.assertTrue(store.verify_event_chronology())
            self.assertTrue(store.verify_event_chain())

    def test_equal_timestamps_are_accepted(self):
        with SQLiteStore() as store:
            first = self.make_event(
                "EVT-001",
                self.BASE_TIME,
            )
            second = self.make_event(
                "EVT-002",
                self.BASE_TIME,
            )

            self.assertTrue(store.append_event(first))
            self.assertTrue(store.append_event(second))

            events = store.all_events()

            self.assertEqual(len(events), 2)
            self.assertEqual(
                [item.sequence_number for item in events],
                [1, 2],
            )
            self.assertTrue(store.verify_event_chronology())
            self.assertTrue(store.verify_event_chain())

    def test_timezone_offsets_are_compared_as_absolute_instants(self):
        offset = timezone(timedelta(hours=2))

        first = self.make_event(
            "EVT-001",
            self.BASE_TIME,
        )
        same_instant_different_offset = self.make_event(
            "EVT-002",
            datetime(2026, 11, 28, 14, 0, tzinfo=offset),
        )
        earlier_instant_different_offset = self.make_event(
            "EVT-003",
            datetime(2026, 11, 28, 13, 59, tzinfo=offset),
        )

        with SQLiteStore() as store:
            self.assertTrue(store.append_event(first))

            # 14:00 UTC+2 is the same instant as 12:00 UTC.
            self.assertTrue(
                store.append_event(same_instant_different_offset)
            )

            # 13:59 UTC+2 is 11:59 UTC and must be rejected.
            with self.assertRaises(EventChronologyError):
                store.append_event(earlier_instant_different_offset)

            events = store.all_events()

            self.assertEqual(len(events), 2)
            self.assertEqual(
                [
                    item.event.occurred_at_utc
                    for item in events
                ],
                [
                    self.BASE_TIME,
                    self.BASE_TIME,
                ],
            )
            self.assertTrue(store.verify_event_chronology())
            self.assertTrue(store.verify_event_chain())

    def test_late_event_is_rejected_without_storage(self):
        with SQLiteStore() as store:
            first = self.make_event(
                "EVT-001",
                self.BASE_TIME,
            )
            latest = self.make_event(
                "EVT-002",
                self.BASE_TIME + timedelta(minutes=10),
            )
            late = self.make_event(
                "EVT-003",
                self.BASE_TIME + timedelta(minutes=5),
            )

            store.append_event(first)
            store.append_event(latest)

            with self.assertRaises(EventChronologyError):
                store.append_event(late)

            self.assertEqual(
                [item.event.event_id for item in store.all_events()],
                ["EVT-001", "EVT-002"],
            )
            self.assertIsNone(store.get_event("EVT-003"))
            self.assertTrue(store.verify_event_chronology())
            self.assertTrue(store.verify_event_chain())

            # A rejected event must not damage the ability to append
            # a later valid event.
            later = self.make_event(
                "EVT-004",
                self.BASE_TIME + timedelta(minutes=15),
            )

            self.assertTrue(store.append_event(later))
            self.assertEqual(len(store.all_events()), 3)
            self.assertTrue(store.verify_event_chain())

    def test_retry_of_older_existing_event_remains_idempotent(self):
        with SQLiteStore() as store:
            first = self.make_event(
                "EVT-001",
                self.BASE_TIME,
            )
            second = self.make_event(
                "EVT-002",
                self.BASE_TIME + timedelta(minutes=10),
            )

            store.append_event(first)
            store.append_event(second)
            self.assertFalse(store.append_event(first))
            self.assertEqual(len(store.all_events()), 2)
            self.assertTrue(store.verify_event_chronology())
            self.assertTrue(store.verify_event_chain())

    def test_conflicting_old_event_id_still_raises_duplicate_error(self):
        with SQLiteStore() as store:
            first = self.make_event(
                "EVT-001",
                self.BASE_TIME,
            )
            second = self.make_event(
                "EVT-002",
                self.BASE_TIME + timedelta(minutes=10),
            )
            conflicting = self.make_event(
                "EVT-001",
                self.BASE_TIME,
                description="Changed event content",
            )

            store.append_event(first)
            store.append_event(second)

            with self.assertRaises(DuplicateEventError):
                store.append_event(conflicting)

            self.assertEqual(len(store.all_events()), 2)
            self.assertTrue(store.verify_event_chain())

    def test_chronology_and_old_retries_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "world.sqlite3"

            first = self.make_event(
                "EVT-001",
                self.BASE_TIME,
            )
            second = self.make_event(
                "EVT-002",
                self.BASE_TIME + timedelta(minutes=10),
            )
            late = self.make_event(
                "EVT-003",
                self.BASE_TIME + timedelta(minutes=5),
            )
            third = self.make_event(
                "EVT-004",
                self.BASE_TIME + timedelta(minutes=15),
            )

            with SQLiteStore(database_path) as store:
                store.append_event(first)
                store.append_event(second)

            with SQLiteStore(database_path) as reopened:
                self.assertFalse(reopened.append_event(first))

                with self.assertRaises(EventChronologyError):
                    reopened.append_event(late)

                self.assertTrue(reopened.append_event(third))
                self.assertEqual(
                    [
                        item.event.event_id
                        for item in reopened.all_events()
                    ],
                    ["EVT-001", "EVT-002", "EVT-004"],
                )
                self.assertTrue(reopened.verify_event_chronology())
                self.assertTrue(reopened.verify_event_chain())


if __name__ == "__main__":
    unittest.main()
