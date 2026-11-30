[07_PROVENANCE_CHAIN_SPEC_v0.1.0.md](https://github.com/user-attachments/files/35602802/07_PROVENANCE_CHAIN_SPEC_v0.1.0.md)
# PROVENANCE CHAIN

**Project:** VITA-NPS11  
**Architecture:** C3A — Consequence-Centered Character Architecture  
**Document ID:** C3A-ARCH-007  
**Version:** 0.1.0-draft  
**Status:** ENGINEERING SPECIFICATION DRAFT  
**Author:** Хальвита Евгений Александрович (HALVITA)  
**Updated:** 2026-11-30

---

## 1. Purpose

This document specifies a minimal, persistent provenance chain for VITA-NPS11.

The purpose is to make it possible to answer, for a persisted character-state change:

1. Which objective world event is the upstream origin?
2. Which character-specific perception record represents the character's information about that event?
3. Which consequence was derived from that perception?
4. Which typed state effect was produced from that consequence?
5. Which state application committed the effect?
6. Which character-state transition or resulting snapshot was produced?

The chain must preserve the distinction between objective world facts, a character's recorded perception, an interpreted consequence, a proposed or applied effect, and the resulting state.

A provenance link records lineage. It does not prove that a perception is true, that an inference is correct, or that a consequence is justified.

## 2. Current implementation baseline

VITA-NPS11 already contains important provenance mechanisms. The implementation must extend them, not duplicate them.

| Existing component | Existing provenance capability |
|---|---|
| `SQLiteStore.world_events` | Append-only event ledger with sequence numbers, previous hashes and SHA-256 event hashes |
| `SQLiteStore.memory_traces` | Each `PerceptionRecord` stores `event_id`; storage validates that the referenced event exists |
| `SQLiteStore.consequences` | Each `ConsequenceRecord` stores `source_event_id` and `source_trace_id`; storage verifies that the trace belongs to the same character and event |
| `PerceptionRecord` | Character-specific observation with source classification, timestamp, confidence and salience |
| `ConsequenceRecord` | Character-specific consequence linked to its source event and trace |
| Character-state application | Existing state/effect pipeline persists typed effects and state changes; exact application-level provenance coverage must be audited before implementation |

Relevant source files include:

- `src/vita_nps11/storage/sqlite_store.py`
- `src/vita_nps11/domain/events.py`
- `src/vita_nps11/domain/perception.py`
- `src/vita_nps11/domain/consequences.py`
- `src/vita_nps11/memory/engine.py`

The event hash chain protects the ordered event ledger against undetected content or ordering changes when verified. It is not a complete provenance chain for character cognition or state changes.

The existing event → perception → consequence references are useful foreign-key lineage. They do not, by themselves, establish the complete path from a consequence through a typed effect to a committed state transition.

## 3. Architectural objective

Add the smallest practical mechanism that records and validates the downstream lineage of a character-state application while reusing existing identifiers and domain records.

Target conceptual chain:

`WorldEvent → PerceptionRecord → ConsequenceRecord → CharacterStateEffect → StateApplication → CharacterState snapshot`

The chain is character-scoped from the perception stage onward.

The implementation must be able to trace a committed state application backwards to its source consequence, perception trace and world event, and validate every relationship along that path.

A state change with missing, mismatched or unverifiable provenance must not be reported as provenance-complete.

## 4. Non-goals

This first implementation does not attempt to provide:

- a general graph database or arbitrary provenance graph;
- LLM reasoning provenance or prompt/token-level tracing;
- proof that a perception or inference is objectively true;
- belief revision, contradiction resolution or event replay;
- a tamper-proof external audit service;
- cryptographic signatures or protection against a privileged attacker who can rewrite the database and recompute hashes;
- cross-character event-wide atomicity;
- a new event hash-chain implementation;
- a replacement for existing event, perception, consequence or effect models;
- a general permissions framework;
- a full observability, telemetry or analytics platform.

## 5. Design principles

### 5.1. Extend, do not duplicate

Do not create a second event ledger, second memory-trace table, or parallel consequence model. Reuse existing identifiers and validated relationships.

### 5.2. Preserve epistemic distinctions

`WorldEvent` describes what happened in the simulated world. `PerceptionRecord` describes what one character recorded as available to them. A `ConsequenceRecord` describes an interpretation or consequence associated with that experience. None of these records should be silently substituted for another.

### 5.3. Preserve character ownership

From `PerceptionRecord` onward, every provenance record must retain the owning `character_id`. A chain must not cross character ownership unless a future explicitly designed transfer/communication operation records that transfer.

### 5.4. Append-only application history

A committed application record is historical evidence of an application attempt that succeeded. It must not be silently rewritten when a later state is produced. Corrections, if ever required, must be represented as additional records with explicit relationships, not mutation of historical facts.

### 5.5. Atomicity

The provenance record for a state application must be committed in the same SQLite transaction as the corresponding effect application and resulting state snapshot, wherever the existing state-application storage boundary permits this.

If the current implementation cannot guarantee this without broad refactoring, the implementation must first identify the exact transaction boundary and propose the smallest safe change. It must not claim atomic provenance when records are written separately.

### 5.6. Missing is not zero

Missing provenance must remain explicitly missing or incomplete. It must never be replaced with a fabricated identifier, empty success marker, default event, or inferred source.

## 6. Proposed provenance record

The first implementation should use a compact immutable record, tentatively named `StateApplicationProvenance`.

The exact module location must be confirmed against the current state-application package before code is written.

Minimum fields:

| Field | Type | Purpose |
|---|---|---|
| `application_id` | non-empty string | Unique identity of this committed application |
| `character_id` | non-empty string | Character whose state was changed |
| `effect_id` | non-empty string | Typed effect applied |
| `consequence_id` | non-empty string | Consequence that produced the effect |
| `source_trace_id` | non-empty string | Character perception supporting the consequence |
| `source_event_id` | non-empty string | Objective event referenced by the perception |
| `applied_at` | timezone-aware datetime | Time the application was committed |
| `previous_state_fingerprint` | non-empty string or explicitly nullable, subject to existing state-store contract | Identifies the input state snapshot |
| `resulting_state_fingerprint` | non-empty string | Identifies the resulting state snapshot |

The record may include a schema/version field if required by existing serialization conventions. Do not add speculative fields such as LLM prompt text, model identity, free-form rationales, or arbitrary parent lists in this first version.

Fingerprints must be deterministic over canonical state serialization. The implementation must define canonical ordering and numeric serialization before computing them. A fingerprint identifies serialized content; it is not proof of authenticity.

If the current effect model already stores `consequence_id`, `character_id` and a stable effect ID, reuse those fields rather than duplicating them in unrelated structures. The provenance record still needs enough information to verify the complete source path without trusting caller-supplied redundant values.

## 7. Validation rules

A provenance-complete state application must satisfy all of the following:

1. The referenced effect exists and has the supplied `effect_id`.
2. The effect belongs to the same `character_id` as the application.
3. The referenced consequence exists.
4. The effect's source consequence matches `consequence_id`.
5. The consequence belongs to the same character.
6. The consequence references the supplied `source_trace_id`.
7. The perception trace belongs to the same character.
8. The perception trace references the supplied `source_event_id`.
9. The referenced world event exists.
10. The application timestamp is timezone-aware.
11. The resulting state belongs to the same character.
12. The state fingerprint matches the canonical serialized resulting state.
13. A duplicate `application_id` with identical content is idempotent.
14. Reusing an `application_id` with different content raises a dedicated conflict error.
15. A failed validation writes no provenance record and does not leave a partial state application.

Where an existing model does not expose a required relationship, the implementation must add the narrowest necessary link at the correct layer. It must not infer the relationship from descriptions or timestamps.

## 8. Retrieval contract

The first implementation should expose a narrow query for retrieving provenance by `application_id`, and, if consistent with existing repository conventions, listing application provenance for one character.

A character-scoped query must filter by `character_id` at the storage layer. It must not load all characters' application histories and filter them only after retrieval.

The result must be immutable and must not expose unrestricted storage handles.

The retrieval API should distinguish:

- a complete, validated chain;
- a missing application;
- a broken or mismatched chain;
- a legacy state change for which no provenance record exists.

Legacy absence must not be misreported as corruption or as a complete chain.

## 9. Error behavior

Use explicit, typed errors for at least:

- missing source record;
- character ownership mismatch;
- effect/consequence mismatch;
- broken provenance link;
- duplicate application ID with conflicting content;
- invalid or mismatched state fingerprint.

Follow existing project naming and error conventions where possible. Avoid catching broad exceptions and converting them into successful or empty results.

## 10. Transaction boundary

The provenance record describes a committed state change, not merely a proposed change.

The implementation must inspect the existing `apply_effect_once` and state-store transaction flow before modifying it.

Required behavior:

- if effect application fails, no committed provenance record remains;
- if provenance persistence fails, the state/effect application must roll back;
- if the operation is retried with the same idempotency identity and same content, it must not apply the effect twice;
- if the same identity is reused with different content, the operation must fail;
- after closing and reopening SQLite, the application and its provenance must both remain available.

Do not widen this guarantee to all participants in a multi-character world event. The existing per-character atomicity boundary remains distinct from event-wide atomicity.

## 11. Access Boundary integration

`CharacterKnowledgeAccessBoundary` remains the character-facing retrieval boundary for remembered information.

The provenance repository is a trusted application/infrastructure component. It must not be injected directly into a character-facing consumer in a way that exposes other characters' histories.

A future character-facing provenance query, if required, must be bound to one character in the same manner as the Access Boundary. This first implementation should not expand the Access Boundary API unless a concrete use case and tests require it.

## 12. Required tests

The implementation must add deterministic tests covering at least:

| ID | Test requirement |
|---|---|
| PROV-001 | Valid event → trace → consequence → effect → application chain is persisted |
| PROV-002 | Retrieved chain preserves all source identifiers |
| PROV-003 | Character ownership mismatch is rejected |
| PROV-004 | Consequence-to-trace mismatch is rejected |
| PROV-005 | Trace-to-event mismatch is rejected |
| PROV-006 | Effect-to-consequence mismatch is rejected |
| PROV-007 | Missing source record is rejected |
| PROV-008 | Duplicate identical application is idempotent |
| PROV-009 | Duplicate application ID with different content is rejected |
| PROV-010 | Provenance write failure rolls back the state/effect application |
| PROV-011 | State fingerprint is deterministic |
| PROV-012 | Modified resulting state does not validate against stored fingerprint |
| PROV-013 | Provenance survives database close and reopen |
| PROV-014 | Character-scoped retrieval does not return another character's application |
| PROV-015 | Legacy state without provenance is reported as missing/incomplete, not complete |
| PROV-016 | Failed validation leaves no partial provenance record |

Tests must use the actual public repository/application APIs wherever possible. Avoid tests that only inspect private attributes or duplicate implementation logic.

## 13. Implementation sequence

Proceed in this order:

1. Audit the current effect and state-application modules and identify the exact transaction that commits `apply_effect_once`.
2. Map existing identifiers from `CharacterStateEffect` to `ConsequenceRecord`, and confirm whether `consequence_id` is already retained.
3. Select the smallest storage location for application provenance, reusing the existing SQLite database and transaction manager.
4. Implement the immutable provenance record and typed validation errors.
5. Persist provenance atomically with the state/effect application.
6. Add narrow retrieval methods.
7. Add the PROV-001–PROV-016 regression tests.
8. Run the full Tests workflow and EXP-001 workflow.
9. Update `C3A_INTEGRATION_MATRIX.md` and `AUDIT_LOG.md` only after implementation and workflow evidence exist.

Do not start EXP-004 implementation until the provenance implementation has passed its tests, unless a concrete dependency requires reordering.

## 14. Acceptance criteria

The first Provenance Chain implementation is complete only when:

- the existing event hash chain remains intact;
- existing event → perception → consequence links remain intact;
- downstream effect → application → resulting-state lineage is recorded;
- all ownership and relationship validations pass;
- application and provenance persistence are atomic at the actual transaction boundary;
- idempotency and restart persistence are tested;
- PROV-001–PROV-016 pass;
- both configured GitHub Actions workflows pass on the final commit;
- documentation describes exactly what is implemented and what remains outside scope.

A green workflow alone does not prove the provenance chain is complete unless the required tests are included in that workflow.

## 15. Explicit limitations

Even after this first implementation, the following remain separate problems:

- whether the character's perception was accurate;
- whether testimony or inference was trustworthy;
- whether a consequence was reasonable;
- whether a character should revise a belief;
- whether an LLM explanation faithfully reflects the actual computation;
- whether multiple characters' state changes are committed as one event-wide transaction;
- whether a privileged database attacker can forge or rewrite provenance.

The provenance chain makes recorded derivation and application lineage inspectable. It does not turn interpretations into objective truth.

---

**End of specification.**
