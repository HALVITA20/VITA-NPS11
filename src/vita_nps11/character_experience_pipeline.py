"""Orchestration of a character's experience lifecycle.

The pipeline connects existing domain engines without duplicating
their validation, memory, consequence, or state-transition logic.

Lifecycle:
    WorldEvent
    -> PerceptionRecord
    -> MemoryEngine
    -> ConsequenceEngine
    -> ConsequenceEffectResolver
    -> CharacterStateApplicationEngine
    -> Persistent CharacterState

The complete lifecycle is executed inside one SQLite transaction.
Any failure rolls back every persistent change made during processing.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from vita_nps11.character_state_engine import (
    CharacterStateApplicationEngine,
)
from vita_nps11.consequence_effect_engine import (
    ConsequenceEffectEngine,
)
from vita_nps11.consequence_effect_resolver import (
    ConsequenceEffectResolver,
)
from vita_nps11.consequence_engine import (
    ConsequenceEngine,
    ConsequenceProposal,
)
from vita_nps11.domain.character_state import CharacterState
from vita_nps11.domain.consequence_effects import CharacterStateEffect
from vita_nps11.domain.consequences import ConsequenceRecord
from vita_nps11.domain.events import WorldEvent
from vita_nps11.domain.perception import PerceptionRecord
from vita_nps11.memory.engine import (
    MemoryEngine,
    RecalledMemory,
)
from vita_nps11.storage.sqlite_store import SQLiteStore


@dataclass(frozen=True, slots=True)
class CharacterExperienceResult:
    """Immutable result of processing one character experience."""

    event_was_new: bool
    memory_was_new: bool
    recalled_memories: tuple[RecalledMemory, ...]
    consequence_was_new: bool
    consequence: ConsequenceRecord
    effect: CharacterStateEffect
    state: CharacterState


class CharacterExperiencePipeline:
    """Coordinate the complete experience-to-state lifecycle.

    The pipeline requires one shared store implementing the SQLiteStore
    contract and character-state effect application contract.

    Individual engines remain responsible for their own validation
    and persistence guarantees. Their writes participate in the
    outer transaction opened by process_experience().
    """

    def __init__(
        self,
        store: SQLiteStore,
        effect_resolver: ConsequenceEffectResolver,
    ) -> None:
        if not isinstance(store, SQLiteStore):
            raise TypeError("store must be a SQLiteStore")

        if not isinstance(
            effect_resolver,
            ConsequenceEffectResolver,
        ):
            raise TypeError(
                "effect_resolver must be a ConsequenceEffectResolver"
            )

        if not callable(getattr(store, "apply_effect_once", None)):
            raise TypeError(
                "store must support atomic apply_effect_once"
            )

        if not callable(getattr(store, "transaction", None)):
            raise TypeError(
                "store must support nested transactions"
            )

        self.store = store
        self.memory_engine = MemoryEngine(store)
        self.consequence_engine = ConsequenceEngine(store)
        self.effect_resolver = effect_resolver

        self.effect_validator = ConsequenceEffectEngine(store)
        self.state_application_engine = (
            CharacterStateApplicationEngine(
                effect_validator=self.effect_validator,
                state_store=store,
            )
        )

    def process_experience(
        self,
        *,
        event: WorldEvent,
        perception: PerceptionRecord,
        proposal: ConsequenceProposal,
        initial_state: CharacterState,
        now: datetime,
        context_tags: tuple[str, ...] = (),
        recall_limit: int = 10,
    ) -> CharacterExperienceResult:
        """Process one experience as a single atomic database operation.

        Identical event, memory, consequence, and effect retries are
        delegated to the idempotency guarantees of their stores.

        All persistent writes are enclosed by one outer transaction.
        Repository methods use nested SAVEPOINTs, so their successful
        completion does not commit the outer experience transaction.

        If any operation raises an exception, the complete experience
        is rolled back.

        The caller supplies the perception and consequence proposal.
        This pipeline does not infer psychological interpretations
        or consequences from free-form text.
        """

        if not isinstance(event, WorldEvent):
            raise TypeError("event must be a WorldEvent")

        if not isinstance(perception, PerceptionRecord):
            raise TypeError(
                "perception must be a PerceptionRecord"
            )

        if not isinstance(proposal, ConsequenceProposal):
            raise TypeError(
                "proposal must be a ConsequenceProposal"
            )

        if not isinstance(initial_state, CharacterState):
            raise TypeError(
                "initial_state must be a CharacterState"
            )

        if perception.event_id != event.event_id:
            raise ValueError(
                "perception event_id must match the supplied event"
            )

        if perception.character_id != proposal.character_id:
            raise ValueError(
                "perception and proposal must belong to the same character"
            )

        if perception.trace_id != proposal.source_trace_id:
            raise ValueError(
                "proposal source_trace_id must match the perception"
            )

        if initial_state.character_id != proposal.character_id:
            raise ValueError(
                "initial_state must belong to the proposal character"
            )

        if not isinstance(now, datetime):
            raise TypeError("now must be a datetime")

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware")

        if not isinstance(context_tags, tuple):
            raise TypeError("context_tags must be a tuple")

        if isinstance(recall_limit, bool) or not isinstance(
            recall_limit,
            int,
        ):
            raise TypeError("recall_limit must be an integer")

        if recall_limit < 1:
            raise ValueError("recall_limit must be at least 1")

        # The complete causal lifecycle is one atomic unit.
        with self.store.transaction():

            # 1. Persist the objective world event.
            event_was_new = self.store.append_event(event)

            # 2. Record this character's subjective perception.
            memory_was_new = self.memory_engine.remember(perception)

            # 3. Retrieve relevant character-specific memories.
            recalled_memories = self.memory_engine.recall(
                perception.character_id,
                now=now,
                context_tags=context_tags,
                limit=recall_limit,
            )

            # 4. Validate and persist the proposed consequence.
            consequence_was_new = self.consequence_engine.submit(
                proposal
            )

            # 5. Retrieve the exact persisted consequence.
            consequences = self.store.consequences_for_character(
                proposal.character_id
            )

            consequence = next(
                (
                    item
                    for item in consequences
                    if item.consequence_id == proposal.consequence_id
                ),
                None,
            )

            if consequence is None:
                raise RuntimeError(
                    "submitted consequence was not found in storage"
                )

            # 6. Convert the consequence into a deterministic state effect.
            effect = self.effect_resolver.resolve(consequence)

            # 7. Validate provenance, calculate the transition,
            #    and persist the effect and resulting state.
            updated_state = self.state_application_engine.apply(
                initial_state,
                effect,
                require_provenance=True,
            )

            result = CharacterExperienceResult(
                event_was_new=event_was_new,
                memory_was_new=memory_was_new,
                recalled_memories=recalled_memories,
                consequence_was_new=consequence_was_new,
                consequence=consequence,
                effect=effect,
                state=updated_state,
            )

        # Returning after leaving the transaction context ensures that
        # the outer COMMIT has completed successfully.
        return result
