
"""Retrieval of persistent consequences for character decision contexts.

This module selects consequences relevant to a character and an optional
interaction target. It does not interpret descriptions or modify state.
"""

from __future__ import annotations

from dataclasses import dataclass

from vita_nps11.domain.consequences import ConsequenceRecord
from vita_nps11.storage.sqlite_store import SQLiteStore


@dataclass(frozen=True, slots=True)
class ConsequenceContext:
    """Immutable collection of consequences relevant to one situation."""

    character_id: str
    target_character_id: str | None
    consequences: tuple[ConsequenceRecord, ...]

    @property
    def is_empty(self) -> bool:
        return not self.consequences

    @property
    def consequence_count(self) -> int:
        return len(self.consequences)


class ConsequenceContextBuilder:
    """Builds a filtered consequence context from persistent storage.

    When a target character is specified, the context includes:
    - consequences affecting the character generally;
    - consequences specifically targeting that character.

    When no target is specified, all consequences belonging to the
    character are included.
    """

    def __init__(self, store: SQLiteStore) -> None:
        self.store = store

    def build(
        self,
        character_id: str,
        *,
        target_character_id: str | None = None,
        consequence_types: tuple[str, ...] | None = None,
        limit: int | None = None,
    ) -> ConsequenceContext:
        """Retrieve consequences relevant to the requested context.

        Results are ordered chronologically, oldest first.
        If a limit is supplied, the most recent matching records are kept.
        """

        if not isinstance(character_id, str) or not character_id.strip():
            raise ValueError("character_id must be a non-empty string")

        if target_character_id is not None:
            if (
                not isinstance(target_character_id, str)
                or not target_character_id.strip()
            ):
                raise ValueError(
                    "target_character_id must be None or a non-empty string"
                )

        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int):
                raise TypeError("limit must be an integer or None")
            if limit < 1:
                raise ValueError("limit must be at least 1")

        normalized_types = None

        if consequence_types is not None:
            if not isinstance(consequence_types, tuple):
                raise TypeError("consequence_types must be a tuple or None")

            if not consequence_types:
                raise ValueError(
                    "consequence_types cannot be an empty tuple"
                )

            normalized_types = set()

            for consequence_type in consequence_types:
                if (
                    not isinstance(consequence_type, str)
                    or not consequence_type.strip()
                ):
                    raise ValueError(
                        "consequence types must be non-empty strings"
                    )

                normalized_types.add(consequence_type.strip())

        stored = self.store.consequences_for_character(character_id)

        relevant = []

        for consequence in stored:
            if target_character_id is not None:
                if (
                    consequence.target_character_id is not None
                    and consequence.target_character_id
                    != target_character_id
                ):
                    continue

            if (
                normalized_types is not None
                and consequence.consequence_type not in normalized_types
            ):
                continue

            relevant.append(consequence)

        relevant.sort(
            key=lambda item: (
                item.created_at,
                item.consequence_id,
            )
        )

        if limit is not None:
            relevant = relevant[-limit:]

        return ConsequenceContext(
            character_id=character_id,
            target_character_id=target_character_id,
            consequences=tuple(relevant),
        )
