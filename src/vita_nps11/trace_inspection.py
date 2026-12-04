"""Read-only inspection of persisted C3A causal records.

The inspector reconstructs links between world events, perceptions,
consequences, state effects, and state applications.

A successful inspection verifies persisted provenance where an
application exists. It does not infer that recalled memories caused
a consequence. The latest character state is reported separately
from historical state fingerprints.
"""

from __future__ import annotations

from dataclasses import dataclass

from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import CharacterStateEffect
from vita_nps11.domain.consequences import ConsequenceRecord
from vita_nps11.domain.events import WorldEvent
from vita_nps11.domain.state_application_provenance import (
    StateApplicationProvenance,
)
from vita_nps11.storage.character_state_store import (
    InvalidProvenanceChainError,
    SQLiteCharacterStateStore,
)
from vita_nps11.storage.sqlite_store import StoredTrace


@dataclass(frozen=True, slots=True)
class TraceInspectionReport:
    """Immutable result of one trace-inspection request."""

    query_type: str
    query_id: str
    event: WorldEvent | None
    perceptions: tuple[StoredTrace, ...]
    consequences: tuple[ConsequenceRecord, ...]
    effects: tuple[CharacterStateEffect, ...]
    applications: tuple[StateApplicationProvenance, ...]
    current_states: tuple[CharacterState, ...]
    application_checks: tuple[tuple[str, bool], ...]
    issues: tuple[str, ...]
    complete: bool


class TraceInspector:
    """Inspect persisted C3A records through public store methods."""

    def __init__(self, store: SQLiteCharacterStateStore) -> None:
        if not isinstance(store, SQLiteCharacterStateStore):
            raise TypeError(
                "store must be a SQLiteCharacterStateStore"
            )
        self.store = store

    def inspect(
        self,
        *,
        event_id: str | None = None,
        trace_id: str | None = None,
        application_id: str | None = None,
    ) -> TraceInspectionReport:
        """Inspect by exactly one event, trace, or application ID."""

        supplied = (
            ("event_id", event_id),
            ("trace_id", trace_id),
            ("application_id", application_id),
        )
        selected = [
            (name, value)
            for name, value in supplied
            if value is not None
        ]

        if len(selected) != 1:
            raise ValueError(
                "provide exactly one of event_id, trace_id, "
                "or application_id"
            )

        query_type, query_id = selected[0]

        if not isinstance(query_id, str) or not query_id.strip():
            raise ValueError(
                f"{query_type} must be a non-empty string"
            )

        issues: list[str] = []
        perceptions: dict[str, StoredTrace] = {}
        consequences: dict[str, ConsequenceRecord] = {}
        effects: dict[str, CharacterStateEffect] = {}
        applications: dict[str, StateApplicationProvenance] = {}
        current_states: dict[str, CharacterState] = {}
        event: WorldEvent | None = None

        def add_issue(code: str) -> None:
            if code not in issues:
                issues.append(code)

        def load_character_records(character_id: str) -> None:
            for item in self.store.consequences_for_character(
                character_id
            ):
                consequences[item.consequence_id] = item

            try:
                records = self.store.list_state_application_provenance(
                    character_id
                )
                for item in records:
                    applications[item.application_id] = item
            except InvalidProvenanceChainError:
                add_issue("provenance_listing_failed")

            state = self.store.get_character_state(character_id)
            if state is not None:
                current_states[character_id] = state

        if query_type == "event_id":
            event = self.store.get_event(query_id)

            if event is None:
                add_issue("event_not_found")
            else:
                # The event ledger identifies primary participants.
                # Testimony and other non-participant perceptions remain
                # directly discoverable through trace_id.
                character_ids = tuple(
                    participant.character_id
                    for participant in event.participants
                )

                for character_id in character_ids:
                    for item in self.store.traces_for_character(
                        character_id
                    ):
                        if item.record.event_id == query_id:
                            perceptions[item.record.trace_id] = item

                    load_character_records(character_id)

                consequences = {
                    key: item
                    for key, item in consequences.items()
                    if item.source_event_id == query_id
                }
                applications = {
                    key: item
                    for key, item in applications.items()
                    if item.source_event_id == query_id
                }

                if not perceptions:
                    add_issue("no_participant_perceptions_found")

        elif query_type == "trace_id":
            stored_trace = self.store.get_memory_trace(query_id)

            if stored_trace is None:
                add_issue("trace_not_found")
            else:
                perceptions[query_id] = stored_trace
                record = stored_trace.record
                event = self.store.get_event(record.event_id)

                if event is None:
                    add_issue("source_event_not_found")

                load_character_records(record.character_id)

                consequences = {
                    key: item
                    for key, item in consequences.items()
                    if item.source_trace_id == query_id
                }
                applications = {
                    key: item
                    for key, item in applications.items()
                    if item.source_trace_id == query_id
                }

        else:
            try:
                provenance = (
                    self.store.get_state_application_provenance(
                        query_id
                    )
                )
            except InvalidProvenanceChainError:
                provenance = None
                add_issue("provenance_invalid")

            if provenance is None:
                if "provenance_invalid" not in issues:
                    add_issue("application_not_found")
            else:
                applications[provenance.application_id] = provenance

                event = self.store.get_event(
                    provenance.source_event_id
                )
                if event is None:
                    add_issue("source_event_not_found")

                stored_trace = self.store.get_memory_trace(
                    provenance.source_trace_id
                )
                if stored_trace is None:
                    add_issue("source_trace_not_found")
                else:
                    perceptions[stored_trace.record.trace_id] = (
                        stored_trace
                    )

                load_character_records(provenance.character_id)

                consequences = {
                    key: item
                    for key, item in consequences.items()
                    if item.consequence_id == provenance.consequence_id
                }

        # Retrieve the persisted effect for every discovered application.
        for provenance in applications.values():
            try:
                effect = self.store.get_applied_effect(
                    provenance.effect_id
                )
            except (KeyError, TypeError, ValueError):
                effect = None
                add_issue("effect_record_invalid")

            if effect is None:
                if "effect_record_invalid" not in issues:
                    add_issue("effect_not_found")
            else:
                effects[effect.effect_id] = effect

        # Validate consequence -> perception relationships.
        for consequence in consequences.values():
            perception = perceptions.get(
                consequence.source_trace_id
            )

            if perception is None:
                add_issue("consequence_source_trace_missing")
                continue

            record = perception.record

            if (
                record.character_id != consequence.character_id
                or record.event_id != consequence.source_event_id
            ):
                add_issue("consequence_perception_link_mismatch")

        # Validate effect -> consequence relationships.
        for effect in effects.values():
            consequence = consequences.get(effect.consequence_id)

            if consequence is None:
                add_issue("effect_consequence_missing")
            elif consequence.character_id != effect.character_id:
                add_issue("effect_consequence_character_mismatch")

        application_checks: list[tuple[str, bool]] = []

        for provenance in applications.values():
            valid = self.store.verify_state_application_result(
                provenance.application_id
            )

            effect = effects.get(provenance.effect_id)
            if effect is None:
                valid = False
            elif (
                effect.effect_id != provenance.effect_id
                or effect.consequence_id != provenance.consequence_id
                or effect.character_id != provenance.character_id
            ):
                valid = False
                add_issue("application_effect_link_mismatch")

            trace = perceptions.get(provenance.source_trace_id)
            if trace is None:
                valid = False
                add_issue("application_source_trace_missing")
            elif (
                trace.record.character_id != provenance.character_id
                or trace.record.event_id != provenance.source_event_id
            ):
                valid = False
                add_issue("application_source_trace_mismatch")

            consequence = consequences.get(provenance.consequence_id)
            if consequence is None:
                valid = False
                add_issue("application_consequence_missing")
            elif (
                consequence.character_id != provenance.character_id
                or consequence.source_trace_id
                    != provenance.source_trace_id
                or consequence.source_event_id
                    != provenance.source_event_id
            ):
                valid = False
                add_issue("application_consequence_mismatch")

            if not valid:
                add_issue("application_verification_failed")

            application_checks.append(
                (provenance.application_id, valid)
            )

        if event is not None:
            for perception in perceptions.values():
                if perception.record.event_id != event.event_id:
                    add_issue("perception_event_mismatch")

        return TraceInspectionReport(
            query_type=query_type,
            query_id=query_id,
            event=event,
            perceptions=tuple(
                perceptions[key]
                for key in sorted(perceptions)
            ),
            consequences=tuple(
                consequences[key]
                for key in sorted(consequences)
            ),
            effects=tuple(
                effects[key]
                for key in sorted(effects)
            ),
            applications=tuple(
                applications[key]
                for key in sorted(applications)
            ),
            current_states=tuple(
                current_states[key]
                for key in sorted(current_states)
            ),
            application_checks=tuple(application_checks),
            issues=tuple(issues),
            complete=not issues,
        )
