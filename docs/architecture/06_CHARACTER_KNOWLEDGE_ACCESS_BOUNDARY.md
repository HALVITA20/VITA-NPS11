[CHARACTER_KNOWLEDGE_ACCESS_BOUNDARY_SPEC_v0.1.0.md](https://github.com/user-attachments/files/35602030/CHARACTER_KNOWLEDGE_ACCESS_BOUNDARY_SPEC_v0.1.0.md)
# CHARACTER KNOWLEDGE ACCESS BOUNDARY

**Project:** VITA-NPS11
**Architecture:** C3A — Consequence-Centered Character Architecture
**Document ID:** C3A-ARCH-006
**Version:** 0.1.0-draft
**Status:** ENGINEERING SPECIFICATION DRAFT
**Author:** Хальвита Евгений Александрович (HALVITA)
**Updated:** 2026-11-30

---

## 1. Purpose

This document specifies the first minimal Character Knowledge Access Boundary for VITA-NPS11.

The boundary defines how one character receives information that belongs to that character's recorded experience without receiving unrestricted access to the objective world-event ledger.

The immediate engineering objective is narrow:

> A character-facing knowledge interface must return only that character's own recorded perception and memory records. It must not expose `WorldEvent`, the complete world-event ledger, or unrestricted storage methods.

This is an access and data-minimization boundary. It is not a belief system, an LLM runtime, a complete security sandbox, or a provenance-chain implementation.

## 2. Current implementation baseline

The current repository already separates objective world events from character-specific perception records.

Relevant implementation:

| Component | Current responsibility | Source |
|---|---|---|
| `WorldEvent` | Objective representation of a world event | `src/vita_nps11/domain/events.py` |
| `PerceptionRecord` | Character-specific observation of an event | `src/vita_nps11/domain/perception.py` |
| `SQLiteStore` | Persists world events, memory traces and consequences | `src/vita_nps11/storage/sqlite_store.py` |
| `MemoryEngine` | Stores and retrieves character-specific memory traces | `src/vita_nps11/memory/engine.py` |

The current `SQLiteStore` exposes the following methods:

- `get_event(event_id)` returns a complete `WorldEvent`.
- `all_events()` returns the complete stored event ledger.
- `events_for_character(character_id)` filters by participation but returns complete `WorldEvent` objects.
- `traces_for_character(character_id)` returns memory traces belonging to the specified character.

`MemoryEngine.recall(character_id, ...)` retrieves and ranks memory traces for the supplied character ID.

The current API therefore contains the required character-specific records, but it does not yet provide a narrow character-facing interface that prevents callers from accidentally using world-event retrieval methods.

## 3. Architectural objective

Introduce a small application-level boundary between character-facing cognition and unrestricted persistence APIs.

Target flow:

`Trusted Runtime → CharacterKnowledgeAccessBoundary → MemoryEngine.recall() → CharacterKnowledge items`

The boundary must not expose this path to a character-facing consumer:

`Character-facing consumer → SQLiteStore → all_events() / get_event()`

The boundary is responsible for:

1. binding an access object to one character identity;
2. retrieving only memory records for that bound identity;
3. converting internal memory records into a restricted knowledge representation;
4. excluding the objective `WorldEvent` object and unrestricted event-ledger access;
5. validating that every returned memory record belongs to the bound character;
6. failing closed if the underlying retrieval layer returns a record for another character.

## 4. Non-goals

The first implementation must not attempt to implement:

- LLM Cognitive Runtime;
- autonomous goals, planning or action execution;
- belief formation, belief revision or contradiction resolution;
- event replay;
- event-wide atomicity across multiple characters;
- a full provenance graph;
- access control for arbitrary code executing inside the same Python process;
- authentication or authorization of external users;
- a general-purpose permissions framework;
- a new database schema;
- changes to the existing `WorldEvent` serialization format;
- changes to existing memory scoring or ranking behavior.

These are separate concerns and must not be silently bundled into this first boundary.

## 5. Trust model and security limitation

### 5.1. Trusted identity binding

The host application or trusted game runtime is responsible for constructing a boundary object for the correct character.

The character-facing consumer must receive an already-bound boundary object. It must not choose or replace the character ID when making a knowledge request.

The first implementation therefore uses this model:

`Trusted host selects character → creates boundary bound to character_id → passes boundary to that character's consumer`

The public retrieval method must not accept a `character_id` argument.

### 5.2. In-process limitation

Python object encapsulation is not a security sandbox.

A caller with arbitrary access to the process, unrestricted references to `SQLiteStore`, or the ability to inspect private object attributes may bypass an application-level boundary.

The first implementation provides:

- a narrow capability-oriented API;
- data minimization;
- protection against accidental cross-character retrieval through the intended interface;
- regression tests for character ownership isolation.

It does not provide:

- isolation against malicious code running with unrestricted process privileges;
- protection if the host deliberately passes the wrong boundary object;
- protection for other code paths that continue to expose the raw store.

The architecture must describe this limitation explicitly.

## 6. Proposed implementation location

The first implementation is limited to one new module and one new test module.

| Type | Exact path | Operation |
|---|---|---|
| Implementation | `src/vita_nps11/character_knowledge_boundary.py` | CREATE |
| Tests | `tests/test_character_knowledge_boundary.py` | CREATE |

No existing storage, domain, runtime, or memory module is to be replaced as part of the first implementation.

No database migration is required.

No existing public API is to be removed in this first step. Existing unrestricted storage methods remain infrastructure-level APIs and must not be passed to character-facing consumers.

## 7. Public contract

### 7.1. `CharacterKnowledge`

The boundary returns a dedicated immutable knowledge item.

The proposed data fields are:

| Field | Type | Included | Reason |
|---|---|---:|---|
| `trace_id` | `str` | Yes | Identifies the character's recorded perception |
| `character_id` | `str` | Yes | Makes ownership explicit and testable |
| `source` | `PerceptionSource` | Yes | Distinguishes direct, witnessed, testimony, document and inference sources |
| `summary` | `str` | Yes | Contains the information recorded for this character |
| `observed_at` | timezone-aware `datetime` | Yes | Preserves the observation time |
| `salience` | `float` | Yes | Preserves the recorded salience |
| `confidence` | `float` | Yes | Preserves the recorded confidence |
| `context_tags` | `tuple[str, ...]` | Yes | Preserves character-specific context |
| `subject_character_id` | `str \| None` | Yes | Identifies the subject of the perception when present |
| `relevance_score` | `float` | Yes | Exposes the existing memory retrieval score |
| `event_id` | `str` | No | Avoids handing a character-facing consumer a direct lookup key into the world-event ledger |
| `WorldEvent` | object | No | Objective world truth must not be exposed through this interface |
| `StoredEvent` | object | No | Ledger sequence and hash metadata are not character knowledge |
| `SQLiteStore` | object | No | Raw persistence access must not be exposed |

The knowledge item is a projection of an existing `RecalledMemory`. It does not create a new memory, change its contents, or assert that the recorded summary is objectively true.

### 7.2. `CharacterKnowledgeAccessBoundary`

The boundary is bound to exactly one `character_id` at construction.

Proposed constructor:

```python
CharacterKnowledgeAccessBoundary(
    memory_engine,
    *,
    character_id: str,
)
```

Proposed retrieval method:

```python
recall(
    *,
    now: datetime,
    context_tags: tuple[str, ...] = (),
    limit: int = 10,
) -> tuple[CharacterKnowledge, ...]
```

The exact method signature may be adjusted to match repository conventions during implementation, but the following properties are mandatory:

- `character_id` is supplied only when the boundary is constructed.
- `recall()` has no `character_id` parameter.
- The boundary does not expose a public `store` attribute.
- The boundary does not expose `get_event()`, `all_events()` or `events_for_character()`.
- The boundary delegates retrieval and ranking to the existing `MemoryEngine`.
- The boundary maps internal `RecalledMemory` objects to the restricted `CharacterKnowledge` representation.
- The boundary verifies record ownership before returning results.

### 7.3. Ownership verification

For every retrieved item:

`recalled_memory.trace.character_id == boundary.character_id`

If any returned record violates this condition, the boundary must raise a dedicated exception, proposed as:

`KnowledgeBoundaryViolation`

The boundary must fail the complete retrieval call rather than return a partially trusted result.

It must not silently filter out an ownership violation. Silent filtering could conceal a defect in the retrieval layer.

## 8. Information policy

The first implementation uses existing `PerceptionRecord` ownership as its authorization basis.

A character can retrieve only records whose `character_id` equals the identity bound to its boundary object.

The boundary does not infer that a character knows an event merely because the character appears in its participant list.

The boundary does not convert an objective event description into a perception summary.

The boundary does not upgrade a testimony, document or inference source into direct observation.

The existing `PerceptionSource` values remain semantically distinct:

| Source | Meaning |
|---|---|
| `DIRECT` | Information recorded as directly available to the character |
| `WITNESSED` | Information recorded as witnessed by the character |
| `TESTIMONY` | Information received from another source as testimony |
| `DOCUMENT` | Information obtained from a document |
| `INFERENCE` | Information recorded as an inference |

The boundary returns the source classification as stored. It does not independently prove that the original source claim was truthful.

## 9. Required behavior

The first implementation must satisfy all of the following:

1. A boundary is permanently bound to one non-empty character ID for its lifetime.
2. The public retrieval method cannot request a different character ID.
3. Retrieval delegates to `MemoryEngine.recall()` using the bound character ID.
4. Only records owned by the bound character may be returned.
5. Every result is converted into the restricted `CharacterKnowledge` type.
6. No result contains a `WorldEvent` or `StoredEvent`.
7. No result exposes `event_id`.
8. No public property exposes the underlying `MemoryEngine` or `SQLiteStore`.
9. A cross-character record returned by the underlying engine causes `KnowledgeBoundaryViolation`.
10. Existing memory ranking, time validation, context-tag normalization and limit behavior remain the responsibility of `MemoryEngine`.
11. The boundary does not mutate memory records or world events.
12. The boundary does not write to the database.

## 10. Required regression tests

The test module `tests/test_character_knowledge_boundary.py` must cover at least the following cases.

| Test ID | Scenario | Expected result |
|---|---|---|
| KAB-001 | Construct boundary with valid character ID | Construction succeeds |
| KAB-002 | Construct boundary with empty or whitespace-only ID | Rejected |
| KAB-003 | Construct boundary with invalid memory engine dependency | Rejected |
| KAB-004 | Recall with a valid bound character | Only that character's records are returned |
| KAB-005 | Underlying engine contains records for two characters | Boundary returns only records for its bound identity |
| KAB-006 | Attempt to pass another character ID to `recall()` | Public API does not accept the argument |
| KAB-007 | Underlying engine returns a record owned by another character | `KnowledgeBoundaryViolation` is raised |
| KAB-008 | Ownership violation occurs among multiple results | No partial result is returned |
| KAB-009 | Returned item is the restricted knowledge type | No `WorldEvent`, `StoredEvent` or `event_id` is exposed |
| KAB-010 | Source is testimony, document or inference | Source classification is preserved |
| KAB-011 | Context tags and timestamps are projected | Values are preserved |
| KAB-012 | Empty result set | Empty tuple is returned |
| KAB-013 | Retrieval arguments are forwarded | `now`, `context_tags` and `limit` reach `MemoryEngine.recall()` unchanged |
| KAB-014 | Boundary is used for two different character identities | Each boundary returns only its own records |

Tests must be deterministic and must not require an external LLM provider.

## 11. Integration constraints

The first implementation must remain an additive application-layer component.

It must not:

- modify `SQLiteStore` query behavior;
- change `MemoryEngine.recall()` semantics;
- change `PerceptionRecord`;
- change `WorldEvent`;
- change `CharacterExperiencePipeline`;
- change `EventToStateRuntime`;
- add database tables;
- add external dependencies.

The boundary should depend on the existing memory retrieval abstraction and the domain types already used by the repository.

A later integration step may inject a boundary into a character-facing cognitive component. That step is not part of this first implementation because a complete LLM Cognitive Runtime does not yet exist.

## 12. Acceptance criteria

The Access Boundary implementation is accepted only when all of the following are true:

- [ ] The implementation module exists at the specified path.
- [ ] The test module exists at the specified path.
- [ ] All required tests KAB-001 through KAB-014 are implemented or an explicit reason is documented for any adjustment.
- [ ] Cross-character retrieval is rejected.
- [ ] The public retrieval method has no character-ID override.
- [ ] Returned data contains only the restricted knowledge projection.
- [ ] No raw world-event or storage object is exposed through the public boundary API.
- [ ] Existing repository tests remain green.
- [ ] GitHub Actions confirms the relevant test workflow succeeds.
- [ ] The integration matrix is updated only after implementation and workflow verification.

A passing unit test for the new module alone is insufficient to claim that all VITA-NPS11 code paths are isolated. Existing direct storage APIs remain available to trusted infrastructure code.

## 13. Known limitations after the first implementation

Even after the first implementation is accepted, the following limitations remain:

1. Other application code can still call `SQLiteStore.all_events()` and `get_event()`.
2. The boundary cannot prevent a trusted host from passing the wrong boundary object to a character.
3. The boundary does not establish whether testimony or documents are authentic.
4. The boundary does not track the full chain of source, intermediary, transmission and interpretation.
5. The boundary does not resolve conflicting or false beliefs.
6. The boundary does not implement permissions based on social status, location, role or visibility.
7. The boundary does not isolate malicious code running with unrestricted access to the same Python process.

These limitations must remain visible in the architecture documentation.

## 14. Relationship to the Provenance Chain

The Access Boundary answers:

> Which recorded knowledge items may this character-facing component receive?

The Provenance Chain will answer:

> Where did this information originate, through whom or what was it transmitted, and which transformations or interpretations occurred along the way?

These are related but separate responsibilities.

The first Access Boundary version uses the existing `PerceptionRecord` and its `source` field. It does not claim that a complete provenance chain exists.

The next provenance implementation must extend traceability without weakening character-scoped access.

## 15. Engineering sequence

The implementation sequence is:

1. Add `src/vita_nps11/character_knowledge_boundary.py`.
2. Add `tests/test_character_knowledge_boundary.py`.
3. Run the new tests.
4. Run the complete existing test suite.
5. Fix any regressions before adding further architecture.
6. Verify GitHub Actions.
7. Update `docs/C3A_INTEGRATION_MATRIX.md` to reflect the actual verified status.
8. Proceed to the Provenance Chain specification and implementation.

No LLM Cognitive Runtime work is included in this stage.

---

**End of document.**
