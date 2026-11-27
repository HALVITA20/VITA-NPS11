"""SQLite persistence for the objective event ledger and subjective memory traces.

World events are append-only and protected by a SHA-256 hash chain.
Memory traces are stored separately and retain their event provenance.
The store is intentionally synchronous and dependency-free for the first
local prototype; a repository interface can be introduced when concurrency
or remote persistence is required.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from vita_nps11.domain.events import ParticipantRole, WorldEvent
from vita_nps11.domain.perception import PerceptionRecord, PerceptionSource


class DuplicateEventError(ValueError):
    pass


class DuplicateTraceError(ValueError):
    pass


class MissingEventError(KeyError):
    pass


class InvalidPerceptionError(ValueError):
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
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _event_digest(sequence: int, previous_hash: str, payload: str) -> str:
    material = f"{sequence}\\n{previous_hash}\\n{payload}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()


class SQLiteStore:
    """Single-database repository with explicit event/memory separation."""

    GENESIS_HASH = "0" * 64

    def __init__(self, database_path: str | Path = ":memory:") -> None:
        self.database_path = str(database_path)
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()
        self._connection = sqlite3.connect(
            self.database_path,
            check_same_thread=False,
            isolation_level=None,
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA journal_mode = WAL")
        self._create_schema()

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
                    FOREIGN KEY(event_id) REFERENCES world_events(event_id)
                );

                CREATE INDEX IF NOT EXISTS idx_memory_character_time
                    ON memory_traces(character_id, observed_at);

                CREATE INDEX IF NOT EXISTS idx_memory_event
                    ON memory_traces(event_id);
                """
            )

    def append_event(self, event: WorldEvent) -> bool:
        """Append an event. Identical retries are idempotent; conflicting IDs fail."""
        payload = _canonical_json(event.to_record())

        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                existing = self._connection.execute(
                    "SELECT payload_json FROM world_events WHERE event_id = ?",
                    (event.event_id,),
                ).fetchone()

                if existing is not None:
                    if existing["payload_json"] == payload:
                        self._connection.execute("COMMIT")
                        return False
                    raise DuplicateEventError(
                        f"event_id {event.event_id!r} already has different content"
                    )

                latest = self._connection.execute(
                    """
                    SELECT sequence_number, event_hash
                    FROM world_events
                    ORDER BY sequence_number DESC LIMIT 1
                    """
                ).fetchone()

                sequence = 1 if latest is None else int(latest["sequence_number"]) + 1
                previous_hash = self.GENESIS_HASH if latest is None else latest["event_hash"]
                digest = _event_digest(sequence, previous_hash, payload)

                self._connection.execute(
                    """
                    INSERT INTO world_events
                    (sequence_number, event_id, payload_json, previous_hash, event_hash)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (sequence, event.event_id, payload, previous_hash, digest),
                )
                self._connection.execute("COMMIT")
                return True
            except Exception:
                if self._connection.in_transaction:
                    self._connection.execute("ROLLBACK")
                raise

    def get_event(self, event_id: str) -> WorldEvent | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT payload_json FROM world_events WHERE event_id = ?",
                (event_id,),
            ).fetchone()
        return None if row is None else WorldEvent.from_record(json.loads(row["payload_json"]))

    def all_events(self) -> tuple[StoredEvent, ...]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM world_events ORDER BY sequence_number"
            ).fetchall()

        return tuple(
            StoredEvent(
                sequence_number=row["sequence_number"],
                event=WorldEvent.from_record(json.loads(row["payload_json"])),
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

    def add_memory_trace(
        self,
        record: PerceptionRecord,
        role_weight: float,
        source_weight: float,
    ) -> bool:
        if not 0.0 <= role_weight <= 1.0:
            raise ValueError("role_weight must be within [0, 1]")
        if not 0.0 <= source_weight <= 1.0:
            raise ValueError("source_weight must be within [0, 1]")

        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                event_row = self._connection.execute(
                    "SELECT payload_json FROM world_events WHERE event_id = ?",
                    (record.event_id,),
                ).fetchone()
                if event_row is None:
                    raise MissingEventError(record.event_id)

                event = WorldEvent.from_record(json.loads(event_row["payload_json"]))
                role = event.participant_role(record.character_id)

                if record.source in (PerceptionSource.DIRECT, PerceptionSource.WITNESSED):
                    if role is None:
                        raise InvalidPerceptionError(
                            "direct/witnessed perception requires recorded event participation"
                        )
                    if record.source is PerceptionSource.WITNESSED and role is not role.WITNESS:
                        raise InvalidPerceptionError(
                            "witnessed perception requires the WITNESS participant role"
                        )

                existing = self._connection.execute(
                    "SELECT * FROM memory_traces WHERE trace_id = ?",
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
                        and existing["context_tags_json"] == _canonical_json({"tags": record.context_tags})
                        and existing["subject_character_id"] == record.subject_character_id
                        and existing["role_weight"] == role_weight
                        and existing["source_weight"] == source_weight
                    )
                    if same:
                        self._connection.execute("COMMIT")
                        return False
                    raise DuplicateTraceError(
                        f"trace_id {record.trace_id!r} already has different content"
                    )

                self._connection.execute(
                    """
                    INSERT INTO memory_traces (
                        trace_id, character_id, event_id, source, summary,
                        observed_at, salience, confidence, context_tags_json,
                        subject_character_id, role_weight, source_weight
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                self._connection.execute("COMMIT")
                return True
            except Exception:
                if self._connection.in_transaction:
                    self._connection.execute("ROLLBACK")
                raise

    def traces_for_character(self, character_id: str) -> tuple[StoredTrace, ...]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT * FROM memory_traces
                WHERE character_id = ?
                ORDER BY observed_at, trace_id
                """,
                (character_id,),
            ).fetchall()

        traces = []
        for row in rows:
            tags = tuple(json.loads(row["context_tags_json"])["tags"])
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

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def __enter__(self) -> "SQLiteStore":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
