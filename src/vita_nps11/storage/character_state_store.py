
"""SQLite persistence for immutable character states.

Character states are stored as serialized snapshots keyed by character ID.
Saving an identical snapshot is idempotent.

Effect application records and state snapshots can also be committed
atomically, preventing the same effect from changing state more than once.
"""

from __future__ import annotations

import json

from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import CharacterStateEffect
from vita_nps11.storage.sqlite_store import SQLiteStore


class DuplicateAppliedEffectError(ValueError):
    """Raised when an applied effect ID is reused with different content."""


class ConcurrentCharacterStateUpdateError(RuntimeError):
    """Raised when an effect is based on a stale character-state snapshot."""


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

        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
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
                        self._connection.execute("COMMIT")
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

                self._connection.execute("COMMIT")
                return True

            except Exception:
                if self._connection.in_transaction:
                    self._connection.execute("ROLLBACK")
                raise

    def apply_effect_once(
        self,
        effect: CharacterStateEffect,
        expected_state: CharacterState,
        updated_state: CharacterState,
    ) -> CharacterState:
        """Atomically persist an effect application and its resulting state.

        The operation provides three guarantees:

        1. An identical effect ID cannot change state more than once.
        2. Reusing an effect ID with different content is rejected.
        3. A new effect cannot overwrite a state snapshot that differs
           from the expected snapshot supplied by the caller.

        If the effect was already applied, the currently persisted state
        is returned without applying the effect again.

        The effect's provenance must be validated by the application
        layer before this method is called.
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

        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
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

                    result = self._restore_state(
                        current["payload_json"]
                    )
                    self._connection.execute("COMMIT")
                    return result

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

                self._connection.execute("COMMIT")
                return updated_state

            except Exception:
                if self._connection.in_transaction:
                    self._connection.execute("ROLLBACK")
                raise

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
