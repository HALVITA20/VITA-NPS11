"""SQLite persistence for consequence-driven character state effects.

This module extends the canonical SQLiteStore without duplicating its
connection, transaction management, or existing persistence schema.
"""

from __future__ import annotations

from datetime import datetime

from vita_nps11.domain.consequence_effects import CharacterStateEffect
from vita_nps11.storage.sqlite_store import SQLiteStore


class MissingConsequenceError(KeyError):
    """Raised when an effect references a consequence that does not exist."""


class InvalidConsequenceEffectError(ValueError):
    """Raised when an effect conflicts with its source consequence."""


class DuplicateConsequenceEffectError(ValueError):
    """Raised when an effect ID is reused with different content."""


class SQLiteEffectStore(SQLiteStore):
    """SQLiteStore extended with persistent character state effects.

    The effect table references the existing consequences table through
    a foreign key. Effects and consequences therefore share one database
    connection and participate in the same persistence boundary.
    """

    def __init__(self, database_path=":memory:") -> None:
        super().__init__(database_path)
        self._create_effect_schema()

    def _create_effect_schema(self) -> None:
        """Create the additive schema for consequence effects."""
        with self._lock:
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS consequence_effects (
                    effect_id TEXT PRIMARY KEY,
                    consequence_id TEXT NOT NULL,
                    character_id TEXT NOT NULL,
                    state_key TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    value REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    target_character_id TEXT,
                    FOREIGN KEY(consequence_id)
                        REFERENCES consequences(consequence_id)
                );

                CREATE INDEX IF NOT EXISTS idx_effect_character_time
                    ON consequence_effects(character_id, created_at);

                CREATE INDEX IF NOT EXISTS idx_effect_consequence
                    ON consequence_effects(consequence_id);

                CREATE INDEX IF NOT EXISTS idx_effect_target
                    ON consequence_effects(target_character_id);

                CREATE INDEX IF NOT EXISTS idx_effect_state
                    ON consequence_effects(character_id, state_key);
                """
            )

    def add_consequence_effect(
        self,
        effect: CharacterStateEffect,
    ) -> bool:
        """Persist an effect after validating its consequence provenance.

        Identical retries are idempotent and return False.
        A conflicting reuse of effect_id raises
        DuplicateConsequenceEffectError.

        Returns True when a new effect is inserted.
        """
        if not isinstance(effect, CharacterStateEffect):
            raise TypeError(
                "effect must be a CharacterStateEffect"
            )

        values = (
            effect.consequence_id,
            effect.character_id,
            effect.state_key,
            effect.operation.value,
            float(effect.value),
            effect.created_at.isoformat(),
            effect.target_character_id,
        )

        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")

            try:
                consequence = self._connection.execute(
                    """
                    SELECT
                        consequence_id,
                        character_id,
                        created_at,
                        target_character_id
                    FROM consequences
                    WHERE consequence_id = ?
                    """,
                    (effect.consequence_id,),
                ).fetchone()

                if consequence is None:
                    raise MissingConsequenceError(
                        effect.consequence_id
                    )

                if consequence["character_id"] != effect.character_id:
                    raise InvalidConsequenceEffectError(
                        "effect character_id does not match "
                        "the source consequence"
                    )

                if (
                    consequence["target_character_id"]
                    != effect.target_character_id
                ):
                    raise InvalidConsequenceEffectError(
                        "effect target_character_id does not match "
                        "the source consequence"
                    )

                consequence_created_at = datetime.fromisoformat(
                    consequence["created_at"]
                )

                if effect.created_at < consequence_created_at:
                    raise InvalidConsequenceEffectError(
                        "effect cannot predate its source consequence"
                    )

                existing = self._connection.execute(
                    """
                    SELECT
                        consequence_id,
                        character_id,
                        state_key,
                        operation,
                        value,
                        created_at,
                        target_character_id
                    FROM consequence_effects
                    WHERE effect_id = ?
                    """,
                    (effect.effect_id,),
                ).fetchone()

                if existing is not None:
                    if tuple(existing) == values:
                        self._connection.execute("COMMIT")
                        return False

                    raise DuplicateConsequenceEffectError(
                        f"effect_id {effect.effect_id!r} "
                        "already has different content"
                    )

                self._connection.execute(
                    """
                    INSERT INTO consequence_effects (
                        effect_id,
                        consequence_id,
                        character_id,
                        state_key,
                        operation,
                        value,
                        created_at,
                        target_character_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        effect.effect_id,
                        *values,
                    ),
                )

                self._connection.execute("COMMIT")
                return True

            except Exception:
                if self._connection.in_transaction:
                    self._connection.execute("ROLLBACK")
                raise

    def consequence_effects_for_character(
        self,
        character_id: str,
        target_character_id: str | None = None,
        state_key: str | None = None,
        limit: int | None = None,
    ) -> tuple[CharacterStateEffect, ...]:
        """Return persisted effects with optional relationship/state filters.

        Results are ordered chronologically, with effect_id as a stable
        secondary ordering key.
        """
        if not isinstance(character_id, str) or not character_id.strip():
            raise ValueError("character_id must be a non-empty string")

        if target_character_id is not None:
            if (
                not isinstance(target_character_id, str)
                or not target_character_id.strip()
            ):
                raise ValueError(
                    "target_character_id must be None "
                    "or a non-empty string"
                )

        if state_key is not None:
            if not isinstance(state_key, str) or not state_key.strip():
                raise ValueError(
                    "state_key must be None or a non-empty string"
                )

        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int):
                raise TypeError("limit must be an integer or None")
            if limit < 1:
                raise ValueError("limit must be greater than zero")

        query = """
            SELECT *
            FROM consequence_effects
            WHERE character_id = ?
        """
        parameters: list = [character_id]

        if target_character_id is not None:
            query += " AND target_character_id = ?"
            parameters.append(target_character_id)

        if state_key is not None:
            query += " AND state_key = ?"
            parameters.append(state_key)

        query += " ORDER BY created_at, effect_id"

        if limit is not None:
            query += " LIMIT ?"
            parameters.append(limit)

        with self._lock:
            rows = self._connection.execute(
                query,
                tuple(parameters),
            ).fetchall()

        return tuple(
            CharacterStateEffect(
                effect_id=row["effect_id"],
                consequence_id=row["consequence_id"],
                character_id=row["character_id"],
                state_key=row["state_key"],
                operation=__import__(
                    "vita_nps11.domain.consequence_effects",
                    fromlist=["EffectOperation"],
                ).EffectOperation(row["operation"]),
                value=row["value"],
                created_at=datetime.fromisoformat(row["created_at"]),
                target_character_id=row["target_character_id"],
            )
            for row in rows
        )
