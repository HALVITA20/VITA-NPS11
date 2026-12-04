"""SQLite persistence for world events, memory traces, and consequences.

World events are append-only and protected by a SHA-256 hash chain.
Memory traces are stored separately and retain their event provenance.
Consequences are persistent character-specific effects linked to the
memory trace and world event that produced them.

Transactions support nesting through SQLite SAVEPOINTs. This allows
a complete character experience to be committed or rolled back as one
unit while preserving atomicity of individual repository operations.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator

from vita_nps11.domain.consequences import ConsequenceRecord
from vita_nps11.domain.events import WorldEvent
from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource


class DuplicateEventError(ValueError):
    pass


class EventChronologyError(ValueError):
    """Raised when a new event predates the latest stored world event."""


class DuplicateTraceError(ValueError):
    pass


class DuplicateConsequenceError(ValueError):
    pass


class MissingEventError(KeyError):
    pass


class MissingTraceError(KeyError):
    pass


class InvalidPerceptionError(ValueError):
    pass


class InvalidConsequenceError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class StoredEvent:
    sequence_number: int
    event: WorldEvent
    previous_hash: str
    event_hash: str


@dataclass(frozen=True, slots=True)
class StoredTrace:
    record: PerceptionRecord
    role_weight: float
    source_weight: float


def _canonical_json(data: dict) -> str:
    return json.dumps(
        data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _event_digest(sequence: int, previous_hash: str, payload: str) -> str:
    material = f"{sequence}\n{previous_hash}\n{payload}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()


class SQLiteStore:
    """Single-database repository with nested transaction support."""

    GENESIS_HASH = "0" * 64

    def __init__(self, database_path: str | Path = ":memory:") -> None:
        self.database_path = str(database_path)

        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        self._lock = threading.RLock()
        self._transaction_depth = 0
        self._closed = False

        self._connection = sqlite3.connect(
            self.database_path,
            check_same_thread=False,
            isolation_level=None,
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA journal_mode = WAL")

        self._create_schema()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Run an atomic transaction, nesting safely through SAVEPOINTs.

        The outermost transaction acquires a write reservation with
        BEGIN IMMEDIATE. Nested transactions use SAVEPOINT and therefore
        cannot commit changes belonging to their outer transaction.

        The reentrant lock remains held for the complete transaction scope.
        This prevents another thread using this store instance from
        interleaving operations on the shared SQLite connection.

        Any exception rolls back the current transaction scope. An
        exception escaping the outermost scope rolls back every change
        made within that outer transaction.
        """
        with self._lock:
            depth = self._transaction_depth
            savepoint = f"vita_nps11_sp_{depth}"

            if depth == 0:
                self._connection.execute("BEGIN IMMEDIATE")
            else:
                self._connection.execute(
                    f"SAVEPOINT {savepoint}"
                )

            self._transaction_depth = depth + 1

            try:
                yield

            except BaseException:
                try:
                    if depth == 0:
                        if self._connection.in_transaction:
                            self._connection.execute("ROLLBACK")
                    else:
                        self._connection.execute(
                            f"ROLLBACK TO SAVEPOINT {savepoint}"
                        )
                        self._connection.execute(
                            f"RELEASE SAVEPOINT {savepoint}"
                        )
                finally:
                    self._transaction_depth = depth

                raise

            else:
                try:
                    if depth == 0:
                        self._connection.execute("COMMIT")
                    else:
                        self._connection.execute(
                            f"RELEASE SAVEPOINT {savepoint}"
                        )

                except BaseException:
                    try:
                        if depth == 0:
                            if self._connection.in_transaction:
                                self._connection.execute("ROLLBACK")
                        else:
                            self._connection.execute(
                                f"ROLLBACK TO SAVEPOINT {savepoint}"
                            )
                            self._connection.execute(
                                f"RELEASE SAVEPOINT {savepoint}"
                            )
                    finally:
                        self._transaction_depth = depth

                    raise

                self._transaction_depth = depth

    def _create_schema(self) -> None:
        with self._lock:
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS world_events (
                    sequence_number INTEGER PRIMARY KEY,
                    event_id TEXT NOT NULL UNIQUE,
                    payload_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL UNIQUE
                );

                CREATE TABLE IF NOT EXISTS memory_traces (
                    trace_id TEXT PRIMARY KEY,
                    character_id TEXT NOT NULL,
                    event_id TEXT NOT NULL,
                    source TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    observed_at TEXT NOT NULL,
                    salience REAL NOT NULL,
                    confidence REAL NOT NULL,
                    context_tags_json TEXT NOT NULL,
                    subject_character_id TEXT,
                    role_weight REAL NOT NULL,
                    source_weight REAL NOT NULL,
                    FOREIGN KEY(event_id)
                        REFERENCES world_events(event_id)
                );

                CREATE INDEX IF NOT EXISTS idx_memory_character_time
                    ON memory_traces(character_id, observed_at);

                CREATE INDEX IF NOT EXISTS idx_memory_event
                    ON memory_traces(event_id);

                CREATE TABLE IF NOT EXISTS consequences (
                    consequence_id TEXT PRIMARY KEY,
                    character_id TEXT NOT NULL,
                    source_event_id TEXT NOT NULL,
                    source_trace_id TEXT NOT NULL,
                    consequence_type TEXT NOT NULL,
                    description TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    strength REAL NOT NULL,
                    target_character_id TEXT,
                    FOREIGN KEY(source_event_id)
                        REFERENCES world_events(event_id),
                    FOREIGN KEY(source_trace_id)
                        REFERENCES memory_traces(trace_id)
                );

                CREATE INDEX IF NOT EXISTS idx_consequence_character_time
                    ON consequences(character_id, created_at);

                CREATE INDEX IF NOT EXISTS idx_consequence_target
                    ON consequences(target_character_id);
                """
            )

    def append_event(self, event: WorldEvent) -> bool:
        """Append an event while preserving chronological and hash-chain order.

        Identical retries are idempotent, including retries of older events.
        Conflicting event IDs fail. A previously unseen event cannot predate
        the latest event in the world-event ledger.

        Events with equal timestamps are accepted. Their sequence numbers
        provide a deterministic insertion-order tie-breaker.
        """
        if not isinstance(event, WorldEvent):
            raise TypeError("event must be a WorldEvent")

        payload = _canonical_json(event.to_record())
        event_time = event.occurred_at_utc

        with self.transaction():
            existing = self._connection.execute(
                """
                SELECT payload_json
                FROM world_events
                WHERE event_id = ?
                """,
                (event.event_id,),
            ).fetchone()

            if existing is not None:
                if existing["payload_json"] == payload:
                    return False

                raise DuplicateEventError(
                    f"event_id {event.event_id!r} already has different content"
                )

            latest = self._connection.execute(
                """
                SELECT sequence_number, event_hash, payload_json
                FROM world_events
                ORDER BY sequence_number DESC
                LIMIT 1
                """
            ).fetchone()

            if latest is not None:
                latest_payload = json.loads(latest["payload_json"])
                latest_event_time = datetime.fromisoformat(
                    latest_payload["occurred_at"]
                )

                if event_time < latest_event_time:
                    raise EventChronologyError(
                        "new event occurred before the latest stored event: "
                        f"{event_time.isoformat()} < "
                        f"{latest_event_time.isoformat()}"
                    )

            sequence = (
                1
                if latest is None
                else int(latest["sequence_number"]) + 1
            )
            previous_hash = (
                self.GENESIS_HASH
                if latest is None
                else latest["event_hash"]
            )

            digest = _event_digest(
                sequence,
                previous_hash,
                payload,
            )

            self._connection.execute(
                """
                INSERT INTO world_events (
                    sequence_number,
                    event_id,
                    payload_json,
                    previous_hash,
                    event_hash
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    sequence,
                    event.event_id,
                    payload,
                    previous_hash,
                    digest,
                ),
            )

            return True

    def get_event(self, event_id: str) -> WorldEvent | None:
        with self._lock:
            row = self._connection.execute(
                """
                SELECT payload_json
                FROM world_events
                WHERE event_id = ?
                """,
                (event_id,),
            ).fetchone()

        if row is None:
            return None

        return WorldEvent.from_record(json.loads(row["payload_json"]))

    def all_events(self) -> tuple[StoredEvent, ...]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT *
                FROM world_events
                ORDER BY sequence_number
                """
            ).fetchall()

        return tuple(
            StoredEvent(
                sequence_number=row["sequence_number"],
                event=WorldEvent.from_record(
                    json.loads(row["payload_json"])
                ),
                previous_hash=row["previous_hash"],
                event_hash=row["event_hash"],
            )
            for row in rows
        )

    def events_for_character(self, character_id: str) -> tuple[WorldEvent, ...]:
        return tuple(
            item.event
            for item in self.all_events()
            if item.event.participant_role(character_id) is not None
        )

    def verify_event_chain(self) -> bool:
        expected_previous = self.GENESIS_HASH
        expected_sequence = 1

        for stored in self.all_events():
            payload = _canonical_json(stored.event.to_record())

            if stored.sequence_number != expected_sequence:
                return False

            if stored.previous_hash != expected_previous:
                return False

            expected_hash = _event_digest(
                stored.sequence_number,
                stored.previous_hash,
                payload,
            )

            if stored.event_hash != expected_hash:
                return False

            expected_previous = stored.event_hash
            expected_sequence += 1

        return True

    def verify_event_chronology(self) -> bool:
        """Return whether stored events are nondecreasing by occurred_at.

        Equal timestamps are valid. Sequence order breaks ties.
        This check is separate from hash-chain verification because
        chronological validity and cryptographic integrity are distinct
        ledger properties.
        """
        previous_time = None

        for stored in self.all_events():
            current_time = stored.event.occurred_at_utc

            if previous_time is not None and current_time < previous_time:
                return False

            previous_time = current_time

        return True

    def add_memory_trace(
        self,
        record: PerceptionRecord,
        role_weight: float,
        source_weight: float,
    ) -> bool:
        if isinstance(role_weight, bool) or not isinstance(
            role_weight,
            (int, float),
        ):
            raise TypeError("role_weight must be a real number")

        if isinstance(source_weight, bool) or not isinstance(
            source_weight,
            (int, float),
        ):
            raise TypeError("source_weight must be a real number")

        if not 0.0 <= role_weight <= 1.0:
            raise ValueError("role_weight must be within [0, 1]")

        if not 0.0 <= source_weight <= 1.0:
            raise ValueError("source_weight must be within [0, 1]")

        with self.transaction():
            event_row = self._connection.execute(
                """
                SELECT payload_json
                FROM world_events
                WHERE event_id = ?
                """,
                (record.event_id,),
            ).fetchone()

            if event_row is None:
                raise MissingEventError(record.event_id)

            event = WorldEvent.from_record(
                json.loads(event_row["payload_json"])
            )

            role = event.participant_role(record.character_id)

            if record.source in (
                PerceptionSource.DIRECT,
                PerceptionSource.WITNESSED,
            ):
                if role is None:
                    raise InvalidPerceptionError(
                        "direct/witnessed perception requires "
                        "recorded event participation"
                    )

                if (
                    record.source is PerceptionSource.WITNESSED
                    and role.value != "witness"
                ):
                    raise InvalidPerceptionError(
                        "witnessed perception requires the WITNESS "
                        "participant role"
                    )

            existing = self._connection.execute(
                """
                SELECT *
                FROM memory_traces
                WHERE trace_id = ?
                """,
                (record.trace_id,),
            ).fetchone()

            if existing is not None:
                same = (
                    existing["character_id"] == record.character_id
                    and existing["event_id"] == record.event_id
                    and existing["source"] == record.source.value
                    and existing["summary"] == record.summary
                    and existing["observed_at"] == record.observed_at.isoformat()
                    and existing["salience"] == record.salience
                    and existing["confidence"] == record.confidence
                    and existing["context_tags_json"]
                    == _canonical_json({"tags": record.context_tags})
                    and existing["subject_character_id"]
                    == record.subject_character_id
                    and existing["role_weight"] == role_weight
                    and existing["source_weight"] == source_weight
                )

                if same:
                    return False

                raise DuplicateTraceError(
                    f"trace_id {record.trace_id!r} already has different content"
                )

            self._connection.execute(
                """
                INSERT INTO memory_traces (
                    trace_id,
                    character_id,
                    event_id,
                    source,
                    summary,
                    observed_at,
                    salience,
                    confidence,
                    context_tags_json,
                    subject_character_id,
                    role_weight,
                    source_weight
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.trace_id,
                    record.character_id,
                    record.event_id,
                    record.source.value,
                    record.summary,
                    record.observed_at.isoformat(),
                    record.salience,
                    record.confidence,
                    _canonical_json({"tags": record.context_tags}),
                    record.subject_character_id,
                    role_weight,
                    source_weight,
                ),
            )

            return True

    def traces_for_character(
        self,
        character_id: str,
    ) -> tuple[StoredTrace, ...]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT *
                FROM memory_traces
                WHERE character_id = ?
                ORDER BY observed_at, trace_id
                """,
                (character_id,),
            ).fetchall()

        traces = []

        for row in rows:
            tags = tuple(
                json.loads(row["context_tags_json"])["tags"]
            )

            record = PerceptionRecord(
                trace_id=row["trace_id"],
                character_id=row["character_id"],
                event_id=row["event_id"],
                source=PerceptionSource(row["source"]),
                summary=row["summary"],
                observed_at=datetime.fromisoformat(row["observed_at"]),
                salience=row["salience"],
                confidence=row["confidence"],
                context_tags=tags,
                subject_character_id=row["subject_character_id"],
            )

            traces.append(
                StoredTrace(
                    record=record,
                    role_weight=row["role_weight"],
                    source_weight=row["source_weight"],
                )
            )

        return tuple(traces)

    def get_memory_trace(self, trace_id: str) -> StoredTrace | None:
        """Return one persisted memory trace by its unique ID.

        The character ID is resolved first, then the existing restoration
        path is reused so that trace reconstruction has one implementation.
        """
        if not isinstance(trace_id, str) or not trace_id.strip():
            raise ValueError("trace_id must be a non-empty string")

        with self._lock:
            row = self._connection.execute(
                """
                SELECT character_id
                FROM memory_traces
                WHERE trace_id = ?
                """,
                (trace_id,),
            ).fetchone()

        if row is None:
            return None

        character_id = row["character_id"]

        return next(
            (
                item
                for item in self.traces_for_character(character_id)
                if item.record.trace_id == trace_id
            ),
            None,
        )

    def add_consequence(self, record: ConsequenceRecord) -> bool:
        """Persist a consequence with validated experience provenance.

        Identical retries are idempotent. Reusing an ID with different
        content raises DuplicateConsequenceError.

        A consequence cannot predate the perception trace that produced it.
        Timestamps are compared as timezone-aware absolute instants.
        """
        if not isinstance(record, ConsequenceRecord):
            raise TypeError("record must be a ConsequenceRecord")

        with self.transaction():
            trace = self._connection.execute(
                """
                SELECT character_id, event_id, observed_at
                FROM memory_traces
                WHERE trace_id = ?
                """,
                (record.source_trace_id,),
            ).fetchone()

            if trace is None:
                raise MissingTraceError(record.source_trace_id)

            if (
                trace["character_id"] != record.character_id
                or trace["event_id"] != record.source_event_id
            ):
                raise InvalidConsequenceError(
                    "consequence provenance does not match its source trace"
                )

            source_observed_at = datetime.fromisoformat(
                trace["observed_at"]
            )

            if record.created_at < source_observed_at:
                raise InvalidConsequenceError(
                    "consequence cannot predate its source perception: "
                    f"{record.created_at.isoformat()} < "
                    f"{source_observed_at.isoformat()}"
                )

            values = (
                record.character_id,
                record.source_event_id,
                record.source_trace_id,
                record.consequence_type,
                record.description,
                record.created_at.isoformat(),
                record.strength,
                record.target_character_id,
            )

            existing = self._connection.execute(
                """
                SELECT
                    character_id,
                    source_event_id,
                    source_trace_id,
                    consequence_type,
                    description,
                    created_at,
                    strength,
                    target_character_id
                FROM consequences
                WHERE consequence_id = ?
                """,
                (record.consequence_id,),
            ).fetchone()

            if existing is not None:
                if tuple(existing) == values:
                    return False

                raise DuplicateConsequenceError(
                    f"consequence_id {record.consequence_id!r} "
                    "already has different content"
                )

            self._connection.execute(
                """
                INSERT INTO consequences (
                    consequence_id,
                    character_id,
                    source_event_id,
                    source_trace_id,
                    consequence_type,
                    description,
                    created_at,
                    strength,
                    target_character_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.consequence_id,
                    *values,
                ),
            )

            return True

    def consequences_for_character(
        self,
        character_id: str,
    ) -> tuple[ConsequenceRecord, ...]:
        """Return persisted consequences belonging to one character."""
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT *
                FROM consequences
                WHERE character_id = ?
                ORDER BY created_at, consequence_id
                """,
                (character_id,),
            ).fetchall()

        return tuple(
            ConsequenceRecord(
                consequence_id=row["consequence_id"],
                character_id=row["character_id"],
                source_event_id=row["source_event_id"],
                source_trace_id=row["source_trace_id"],
                consequence_type=row["consequence_type"],
                description=row["description"],
                created_at=datetime.fromisoformat(row["created_at"]),
                strength=row["strength"],
                target_character_id=row["target_character_id"],
            )
            for row in rows
        )

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return

            if self._connection.in_transaction:
                raise RuntimeError(
                    "cannot close SQLiteStore while a transaction is active"
                )

            self._connection.close()
            self._closed = True

    def __enter__(self) -> "SQLiteStore":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
