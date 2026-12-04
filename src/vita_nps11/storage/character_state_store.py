"""SQLite persistence for immutable character states.

Character states are stored as serialized snapshots keyed by character ID.
Saving an identical snapshot is idempotent.

Effect application records and state snapshots can also be committed
atomically, preventing the same effect from changing state more than once.

All write operations use SQLiteStore.transaction(), allowing them to
participate safely in a larger atomic character-experience transaction.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from vita_nps11.domain.state_application_provenance import (
    StateApplicationProvenance,
)

from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import CharacterStateEffect
from vita_nps11.storage.sqlite_store import SQLiteStore


class DuplicateAppliedEffectError(ValueError):
    """Raised when an applied effect ID is reused with different content."""


class ConcurrentCharacterStateUpdateError(RuntimeError):
    """Raised when an effect is based on a stale character-state snapshot."""


class MissingProvenanceSourceError(KeyError):
    """Raised when strict provenance is required but a source record is missing."""


class InvalidProvenanceChainError(ValueError):
    """Raised when persisted provenance links are inconsistent or unverifiable."""


class SQLiteCharacterStateStore(SQLiteStore):
    """Persist character states and atomically track applied effects."""

    def __init__(self, database_path=":memory:") -> None:
        super().__init__(database_path)
        self._create_character_state_schema()

    def _create_character_state_schema(self) -> None:
        """Create additive schemas for state snapshots and applied effects."""
        with self._lock:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS character_states (
                    character_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL
                )
                """
            )
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS applied_character_effects (
                    effect_id TEXT PRIMARY KEY,
                    character_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS state_application_provenance (
                    application_id TEXT PRIMARY KEY,
                    character_id TEXT NOT NULL,
                    effect_id TEXT NOT NULL UNIQUE,
                    consequence_id TEXT NOT NULL,
                    source_trace_id TEXT NOT NULL,
                    source_event_id TEXT NOT NULL,
                    applied_at TEXT NOT NULL,
                    previous_state_fingerprint TEXT NOT NULL,
                    resulting_state_fingerprint TEXT NOT NULL,
                    previous_state_json TEXT NOT NULL,
                    resulting_state_json TEXT NOT NULL,
                    FOREIGN KEY(effect_id)
                        REFERENCES applied_character_effects(effect_id),
                    FOREIGN KEY(consequence_id)
                        REFERENCES consequences(consequence_id),
                    FOREIGN KEY(source_trace_id)
                        REFERENCES memory_traces(trace_id),
                    FOREIGN KEY(source_event_id)
                        REFERENCES world_events(event_id)
                )
                """
            )
            self._connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_state_provenance_character
                ON state_application_provenance(character_id, applied_at)
                """
            )

    @staticmethod
    def _canonical_json(data: dict) -> str:
        """Serialize data into a stable JSON representation."""
        return json.dumps(
            data,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    @staticmethod
    def _restore_state(payload_json: str) -> CharacterState:
        """Restore a character state from its stored JSON snapshot."""
        return CharacterState.from_record(json.loads(payload_json))

    def save_character_state(
        self,
        state: CharacterState,
    ) -> bool:
        """Save a state snapshot.

        Returns True when a new or changed snapshot is stored.
        Returns False when the identical snapshot already exists.
        """
        if not isinstance(state, CharacterState):
            raise TypeError("state must be a CharacterState")

        payload = self._canonical_json(state.to_record())

        with self.transaction():
            existing = self._connection.execute(
                """
                SELECT payload_json
                FROM character_states
                WHERE character_id = ?
                """,
                (state.character_id,),
            ).fetchone()

            if existing is not None:
                if existing["payload_json"] == payload:
                    return False

                self._connection.execute(
                    """
                    UPDATE character_states
                    SET payload_json = ?
                    WHERE character_id = ?
                    """,
                    (payload, state.character_id),
                )
            else:
                self._connection.execute(
                    """
                    INSERT INTO character_states (
                        character_id,
                        payload_json
                    )
                    VALUES (?, ?)
                    """,
                    (state.character_id, payload),
                )

            return True

    @staticmethod
    def _fingerprint(payload_json: str) -> str:
        return hashlib.sha256(payload_json.encode("utf-8")).hexdigest()

    def _source_for_effect(self, effect: CharacterStateEffect):
        """Return the persisted causal chain, or None for legacy unlinked effects.

        Once a consequence row exists, its character, trace, and event links
        must all agree. An absent consequence remains supported for legacy
        direct-engine callers, but receives no provenance record.
        """
        row = self._connection.execute(
            """
            SELECT c.consequence_id, c.character_id AS consequence_character_id,
                   c.source_trace_id, c.source_event_id,
                   t.character_id AS trace_character_id, t.event_id AS trace_event_id,
                   e.event_id AS stored_event_id
            FROM consequences AS c
            LEFT JOIN memory_traces AS t ON t.trace_id = c.source_trace_id
            LEFT JOIN world_events AS e ON e.event_id = c.source_event_id
            WHERE c.consequence_id = ?
            """,
            (effect.consequence_id,),
        ).fetchone()
        if row is None:
            return None
        if (
            row["trace_character_id"] is None
            or row["stored_event_id"] is None
        ):
            raise MissingProvenanceSourceError(
                "effect provenance references a missing trace or world event"
            )
        if (
            row["consequence_character_id"] != effect.character_id
            or row["trace_character_id"] != effect.character_id
            or row["trace_event_id"] != row["source_event_id"]
            or row["stored_event_id"] != row["source_event_id"]
        ):
            raise InvalidProvenanceChainError(
                "effect consequence provenance chain is inconsistent"
            )
        return row

    def get_applied_effect(
        self,
        effect_id: str,
    ) -> CharacterStateEffect | None:
        """Return one persisted state effect by its unique ID.

        This is a read-only lookup. It does not apply the effect or
        modify the character state.
        """
        if not isinstance(effect_id, str) or not effect_id.strip():
            raise ValueError("effect_id must be a non-empty string")

        with self._lock:
            row = self._connection.execute(
                """
                SELECT payload_json
                FROM applied_character_effects
                WHERE effect_id = ?
                """,
                (effect_id,),
            ).fetchone()

        if row is None:
            return None

        return CharacterStateEffect.from_record(
            json.loads(row["payload_json"])
        )

    def get_state_application_provenance(
        self, application_id: str
    ) -> StateApplicationProvenance | None:
        if not isinstance(application_id, str) or not application_id.strip():
            raise ValueError("application_id must be a non-empty string")
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM state_application_provenance WHERE application_id = ?",
                (application_id,),
            ).fetchone()
        if row is None:
            return None
        provenance = StateApplicationProvenance(
            application_id=row["application_id"],
            character_id=row["character_id"],
            effect_id=row["effect_id"],
            consequence_id=row["consequence_id"],
            source_trace_id=row["source_trace_id"],
            source_event_id=row["source_event_id"],
            applied_at=datetime.fromisoformat(row["applied_at"]),
            previous_state_fingerprint=row["previous_state_fingerprint"],
            resulting_state_fingerprint=row["resulting_state_fingerprint"],
        )
        if not self.verify_state_application_result(application_id):
            raise InvalidProvenanceChainError(
                f"application {application_id!r} has broken provenance"
            )
        return provenance

    def list_state_application_provenance(
        self, character_id: str
    ) -> list[StateApplicationProvenance]:
        if not isinstance(character_id, str) or not character_id.strip():
            raise ValueError("character_id must be a non-empty string")
        with self._lock:
            rows = self._connection.execute(
                """SELECT application_id FROM state_application_provenance
                   WHERE character_id = ? ORDER BY applied_at, application_id""",
                (character_id,),
            ).fetchall()
        return [self.get_state_application_provenance(row["application_id"]) for row in rows]

    def verify_state_application_result(
        self, application_id: str, state: CharacterState | None = None
    ) -> bool:
        """Verify stored snapshot bytes, fingerprint, and causal links."""
        if not isinstance(application_id, str) or not application_id.strip():
            raise ValueError("application_id must be a non-empty string")
        if state is not None and not isinstance(state, CharacterState):
            raise TypeError("state must be a CharacterState or None")
        with self._lock:
            row = self._connection.execute(
                """SELECT p.*, a.payload_json AS effect_payload,
                          a.character_id AS applied_character_id
                   FROM state_application_provenance p
                   JOIN applied_character_effects a ON a.effect_id = p.effect_id
                   WHERE p.application_id = ?""",
                (application_id,),
            ).fetchone()
            if row is None:
                return False
            try:
                effect = CharacterStateEffect.from_record(json.loads(row["effect_payload"]))
                source = self._source_for_effect(effect)
                stored_snapshot = self._restore_state(row["resulting_state_json"])
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                return False
            if source is None:
                return False
            if (
                source["source_trace_id"] != row["source_trace_id"]
                or source["source_event_id"] != row["source_event_id"]
                or row["application_id"] != row["effect_id"]
                or row["effect_id"] != effect.effect_id
                or row["character_id"] != effect.character_id
                or row["applied_character_id"] != effect.character_id
                or row["consequence_id"] != effect.consequence_id
                or stored_snapshot.character_id != row["character_id"]
                or self._fingerprint(row["previous_state_json"])
                    != row["previous_state_fingerprint"]
                or self._fingerprint(row["resulting_state_json"])
                    != row["resulting_state_fingerprint"]
            ):
                return False
            if state is not None and state != stored_snapshot:
                return False
            return True

    def apply_effect_once(
        self,
        effect: CharacterStateEffect,
        expected_state: CharacterState,
        updated_state: CharacterState,
        *,
        require_provenance: bool = False,
    ) -> CharacterState:
        """Atomically persist an effect application and its resulting state.

        The operation provides three guarantees:

        1. An identical effect ID cannot change state more than once.
        2. Reusing an effect ID with different content is rejected.
        3. A new effect cannot overwrite a state snapshot that differs
           from the expected snapshot supplied by the caller.

        If the effect was already applied, the currently persisted state
        is returned without applying the effect again.

        When the referenced consequence is persisted, its complete
        consequence-to-trace-to-event chain is checked in this transaction
        and an immutable provenance record is written with both fingerprints
        and the resulting snapshot. Set require_provenance=True for strict
        application paths: missing source records then reject the operation.
        The default False mode preserves the pre-existing low-level direct
        state-engine contract; such unlinked applications remain explicitly
        incomplete and are never assigned fabricated provenance.

        When called inside an existing store transaction, this operation
        uses a nested SAVEPOINT and cannot commit the outer transaction.
        """
        if not isinstance(effect, CharacterStateEffect):
            raise TypeError(
                "effect must be a CharacterStateEffect"
            )

        if not isinstance(expected_state, CharacterState):
            raise TypeError(
                "expected_state must be a CharacterState"
            )

        if not isinstance(updated_state, CharacterState):
            raise TypeError(
                "updated_state must be a CharacterState"
            )
        if not isinstance(require_provenance, bool):
            raise TypeError("require_provenance must be a bool")

        if not (
            effect.character_id
            == expected_state.character_id
            == updated_state.character_id
        ):
            raise ValueError(
                "effect and both states must belong to the same character"
            )

        effect_payload = self._canonical_json(effect.to_record())
        expected_payload = self._canonical_json(
            expected_state.to_record()
        )
        updated_payload = self._canonical_json(
            updated_state.to_record()
        )

        with self.transaction():
            applied = self._connection.execute(
                """
                SELECT character_id, payload_json
                FROM applied_character_effects
                WHERE effect_id = ?
                """,
                (effect.effect_id,),
            ).fetchone()

            if applied is not None:
                if (
                    applied["character_id"] != effect.character_id
                    or applied["payload_json"] != effect_payload
                ):
                    raise DuplicateAppliedEffectError(
                        f"effect_id {effect.effect_id!r} "
                        "already has different applied content"
                    )

                current = self._connection.execute(
                    """
                    SELECT payload_json
                    FROM character_states
                    WHERE character_id = ?
                    """,
                    (effect.character_id,),
                ).fetchone()

                if current is None:
                    raise RuntimeError(
                        "applied effect exists without a character state"
                    )

                provenance_exists = self._connection.execute(
                    "SELECT 1 FROM state_application_provenance WHERE application_id = ?",
                    (effect.effect_id,),
                ).fetchone()
                if provenance_exists is None and require_provenance:
                    raise MissingProvenanceSourceError(
                        f"application {effect.effect_id!r} has no provenance record"
                    )
                if provenance_exists is not None and not self.verify_state_application_result(
                    effect.effect_id
                ):
                    raise InvalidProvenanceChainError(
                        "existing state-application provenance failed verification"
                    )

                return self._restore_state(
                    current["payload_json"]
                )

            current = self._connection.execute(
                """
                SELECT payload_json
                FROM character_states
                WHERE character_id = ?
                """,
                (effect.character_id,),
            ).fetchone()

            if current is not None:
                if current["payload_json"] != expected_payload:
                    raise ConcurrentCharacterStateUpdateError(
                        "character state changed since the "
                        "expected snapshot was supplied"
                    )

            source = self._source_for_effect(effect)
            if source is None and require_provenance:
                raise MissingProvenanceSourceError(
                    f"consequence {effect.consequence_id!r} was not found"
                )

            self._connection.execute(
                """
                INSERT INTO applied_character_effects (
                    effect_id,
                    character_id,
                    payload_json
                )
                VALUES (?, ?, ?)
                """,
                (
                    effect.effect_id,
                    effect.character_id,
                    effect_payload,
                ),
            )

            if current is None:
                self._connection.execute(
                    """
                    INSERT INTO character_states (
                        character_id,
                        payload_json
                    )
                    VALUES (?, ?)
                    """,
                    (
                        updated_state.character_id,
                        updated_payload,
                    ),
                )
            else:
                self._connection.execute(
                    """
                    UPDATE character_states
                    SET payload_json = ?
                    WHERE character_id = ?
                    """,
                    (
                        updated_payload,
                        updated_state.character_id,
                    ),
                )

            if source is not None:
                applied_at = datetime.now(timezone.utc)
                provenance = StateApplicationProvenance(
                    application_id=effect.effect_id,
                    character_id=effect.character_id,
                    effect_id=effect.effect_id,
                    consequence_id=effect.consequence_id,
                    source_trace_id=source["source_trace_id"],
                    source_event_id=source["source_event_id"],
                    applied_at=applied_at,
                    previous_state_fingerprint=self._fingerprint(expected_payload),
                    resulting_state_fingerprint=self._fingerprint(updated_payload),
                )
                self._connection.execute(
                    """INSERT INTO state_application_provenance (
                        application_id, character_id, effect_id, consequence_id,
                        source_trace_id, source_event_id, applied_at,
                        previous_state_fingerprint, resulting_state_fingerprint,
                        previous_state_json, resulting_state_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        provenance.application_id, provenance.character_id,
                        provenance.effect_id, provenance.consequence_id,
                        provenance.source_trace_id, provenance.source_event_id,
                        provenance.applied_at.isoformat(),
                        provenance.previous_state_fingerprint,
                        provenance.resulting_state_fingerprint, expected_payload,
                        updated_payload,
                    ),
                )

            return updated_state

    def get_character_state(
        self,
        character_id: str,
    ) -> CharacterState | None:
        """Restore the latest state snapshot for a character."""
        if not isinstance(character_id, str) or not character_id.strip():
            raise ValueError(
                "character_id must be a non-empty string"
            )

        with self._lock:
            row = self._connection.execute(
                """
                SELECT payload_json
                FROM character_states
                WHERE character_id = ?
                """,
                (character_id,),
            ).fetchone()

        if row is None:
            return None

        return self._restore_state(row["payload_json"])
