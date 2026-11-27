
"""SQLite persistence for immutable character states.

Character states are stored as serialized snapshots keyed by character ID.
Saving an identical snapshot is idempotent. Saving a changed snapshot
updates the current state for that character.
"""

from __future__ import annotations

import json

from vita_nps11.domain.character_state import CharacterState
from vita_nps11.storage.sqlite_store import SQLiteStore


class SQLiteCharacterStateStore(SQLiteStore):
    """Persist and restore the latest state snapshot for each character."""

    def __init__(self, database_path=":memory:") -> None:
        super().__init__(database_path)
        self._create_character_state_schema()

    def _create_character_state_schema(self) -> None:
        """Create the additive schema for character state snapshots."""
        with self._lock:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS character_states (
                    character_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _canonical_json(data: dict) -> str:
        """Serialize state data into a stable JSON representation."""
        return json.dumps(
            data,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    def save_character_state(
        self,
        state: CharacterState,
    ) -> bool:
        """Save the current state snapshot.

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
                        (
                            payload,
                            state.character_id,
                        ),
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
                        (
                            state.character_id,
                            payload,
                        ),
                    )

                self._connection.execute("COMMIT")
                return True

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

        return CharacterState.from_record(
            json.loads(row["payload_json"])
        )
