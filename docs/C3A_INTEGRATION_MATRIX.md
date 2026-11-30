[C3A_INTEGRATION_MATRIX_v1.1_FULL_REPLACEMENT.md](https://github.com/user-attachments/files/35601284/C3A_INTEGRATION_MATRIX_v1.1_FULL_REPLACEMENT.md)
# C3A INTEGRATION MATRIX

**Project:** VITA-NPS11
**Architecture:** C3A — Consequence-Centered Character Architecture
**Document:** C3A Integration Matrix
**Version:** 1.1
**Status:** Engineering Baseline
**Author:** Хальвита Евгений Александрович (HALVITA)
**Updated:** 2026-11-30

---

## 1. Purpose

This document describes the actual implementation and integration status of the C3A components in VITA-NPS11.

Its purpose is to distinguish:

- implemented components;
- components covered by automated tests;
- components experimentally validated in defined scenarios;
- components implemented but not integrated into the main runtime;
- architectural capabilities that are not implemented;
- integration boundaries and unresolved engineering gaps.

The presence of a class, interface, module, or standalone experiment does not by itself establish integration into the main character experience pipeline.

This matrix describes the verified engineering baseline. It does not claim that VITA-NPS11 already implements a complete autonomous NPC cognitive system.

## 2. Scope and evidence

The matrix is based on the repository source structure, architecture audit, experiment specifications, test suite, and the GitHub Actions results reported by the repository author.

### 2.1. Evidence sources

| Evidence | Repository location | Purpose |
|---|---|---|
| Architecture audit | `C3A_ARCHITECTURE_AUDIT.md` | Component inventory, defects, architectural gaps |
| Architecture index | `docs/architecture/00_ARCHITECTURE_MASTER_INDEX.md` | Architecture documentation entry point |
| System vision | `docs/architecture/01_SYSTEM_VISION_AND_SCOPE.md` | System purpose and scope |
| Architecture principles | `docs/architecture/02_ARCHITECTURAL_PRINCIPLES.md` | Design constraints |
| Global architecture | `docs/architecture/03_GLOBAL_SYSTEM_ARCHITECTURE.md` | High-level component structure |
| Boundaries and responsibilities | `docs/architecture/04_SYSTEM_BOUNDARIES_AND_RESPONSIBILITIES.md` | Responsibility separation |
| Canonical terminology | `docs/architecture/05_SYSTEM_GLOSSARY_AND_CANONICAL_TERMINOLOGY.md` | Domain terminology |
| EXP-001 | `experiments/EXP-001_CONSEQUENCE_MEMORY_PERSISTENCE.md` | Memory persistence and retrieval scenario |
| EXP-002 | `experiments/EXP-002_CAUSAL_CONFLICT_INTEGRITY.md` | Causal conflict integrity |
| EXP-003 | `experiments/EXP-003_ATOMIC_EXPERIENCE_PROCESSING.md` | Atomic single-character experience processing |
| EXP-004 specification | `experiments/EXP-004/SPEC.md` | Temporal continuity experiment specification |
| Automated tests | `tests/` | Implementation-level verification |

### 2.2. Engineering audit verification evidence

AUD-001 through AUD-005 have been addressed with implementation changes and regression tests.

The following GitHub Actions results were reported by the repository author:

| Audit | Area | Relevant commits | Tests workflow | EXP-001 workflow | Final status |
|---|---|---|---|---|---|
| AUD-001 | Event context tags propagation | `817fe8f`, `0148c52` | #139, #140 | #91, #92 | SUCCESS |
| AUD-002 | Nested SQLite transactions | `8681527`, `dd9edcd` | #142, #143 | #93, #94 | SUCCESS |
| AUD-003 | Perception context tags validation | `52adbb3`, `a15a646` | #144, #145 | #95, #96 | SUCCESS |
| AUD-004 | Perception subject identifier validation | `b869cc3`, `0cd0f9e` | #146, #147 | #97, #98 | SUCCESS |
| AUD-005 | World event participants validation | `1bc29d2` — final verified state | #151 | #102 | SUCCESS |

AUD-005 had intermediate unsuccessful workflow runs (#149, #150, #100 and #101). The final reported state was verified by Tests #151 and EXP-001 #102.

These results establish successful execution of the reported workflows. They do not establish that broader architectural gaps have been resolved.

## 3. Status definitions

| Status | Meaning |
|---|---|
| `IMPLEMENTED` | Functionality exists in the source code |
| `TESTED` | Automated tests cover the functionality |
| `EXPERIMENTALLY VALIDATED` | A defined experiment has demonstrated the functionality within its stated scenario |
| `PARTIALLY IMPLEMENTED` | Some required functionality exists, but the complete capability is not provided |
| `IMPLEMENTED / NOT INTEGRATED` | A component exists and may have tests, but is not called by the main runtime |
| `NOT IMPLEMENTED` | The capability is not implemented in the current architecture |
| `NOT VERIFIED` | Available evidence is insufficient to establish the required guarantee |

Statuses are capability-specific. A component can be implemented and tested while the larger system capability that depends on it remains incomplete.

## 4. Main C3A processing pipeline

The main single-character experience pipeline is:

`WorldEvent → PerceptionRecord → MemoryTrace → Consequence → Effect → CharacterState`

The actual processing is performed by `CharacterExperiencePipeline.process_experience()`.

### 4.1. Main pipeline integration

| Stage | Component | Source file | Main pipeline integration | Verification status |
|---|---|---|---|---|
| World event | `WorldEvent` | `domain/events.py` | Input to experience processing | IMPLEMENTED / TESTED |
| Event persistence | `SQLiteStore` | `storage/sqlite_store.py` | Stores authoritative event records | IMPLEMENTED / TESTED |
| Individual perception | `PerceptionRecord` | `domain/perception.py` | Supplied to experience processing | IMPLEMENTED / TESTED |
| Event interpretation | `EventInterpretationPolicy` | `event_interpretation_policy.py` | Used by multi-character runtime | IMPLEMENTED / TESTED |
| Memory storage | `MemoryEngine` | `memory/engine.py` | Stores individual memory traces | IMPLEMENTED / TESTED |
| Memory scoring | `MemoryScoring` | `memory/scoring.py` | Used during memory retrieval | IMPLEMENTED / TESTED |
| Memory retrieval | `MemoryEngine.recall()` | `memory/engine.py` | Called by experience pipeline | IMPLEMENTED / TESTED |
| Consequence proposal | `ConsequenceProposal` | `domain/consequences.py` | Supplied to pipeline externally | IMPLEMENTED / TESTED |
| Consequence persistence | Consequence storage | `storage/sqlite_store.py` | Stores consequences | IMPLEMENTED / TESTED |
| Effect resolution | `ConsequenceEffectResolver` | `consequence_effect_resolver.py` | Converts consequence into typed effect | IMPLEMENTED / TESTED |
| Effect validation | `ConsequenceEffectEngine` | `consequence_effect_engine.py` | Validates effect application | IMPLEMENTED / TESTED |
| State transition | `CharacterStateTransitionEngine` | `domain/character_state_transition.py` | Computes state transition | IMPLEMENTED / TESTED |
| State application | Character state engine | `character_state_engine.py` | Applies validated state changes | IMPLEMENTED / TESTED |
| State persistence | `SQLiteCharacterStateStore` | `storage/character_state_store.py` | Persists state and applied effects | IMPLEMENTED / TESTED |
| Transaction boundary | `SQLiteStore.transaction()` | `storage/sqlite_store.py` | Wraps one character experience | IMPLEMENTED / TESTED |
| Pipeline orchestration | `CharacterExperiencePipeline` | `character_experience_pipeline.py` | Coordinates the complete sequence | IMPLEMENTED / TESTED; EXP-003 validation |

### 4.2. Important pipeline boundary

Memory retrieval is integrated into the main pipeline.

However, retrieved memories are returned as `recalled_memories`. They are not automatically passed into `ConsequenceEngine` to generate or revise the `ConsequenceProposal`.

The current processing model is therefore:

`Experience Input → Memory Storage / Retrieval → Externally Supplied Consequence Proposal → Effect → CharacterState`

It is not yet:

`Perception → Memory Interpretation → Deliberation → Decision → Autonomous Consequence Proposal`

This distinction is an architectural boundary, not a claim that memory retrieval itself is missing.

## 5. Multi-character runtime

| Capability | Component | Source file | Status |
|---|---|---|---|
| Multi-character event processing | `EventToStateRuntime` | `event_to_state_runtime.py` | IMPLEMENTED / TESTED |
| Role-dependent interpretation | `EventInterpretationPolicy` | `event_interpretation_policy.py` | IMPLEMENTED / TESTED |
| Individual perception generation | Runtime policy processing | `event_to_state_runtime.py` | IMPLEMENTED / TESTED |
| Individual consequence proposals | Runtime policy processing | `event_to_state_runtime.py` | IMPLEMENTED / TESTED |
| Stable trace and consequence identifiers | Runtime identifier generation | `event_to_state_runtime.py` | IMPLEMENTED / TESTED |
| Sequential participant processing | `EventToStateRuntime` | `event_to_state_runtime.py` | IMPLEMENTED / TESTED |
| Event-wide atomicity across participants | No integrated implementation | — | NOT IMPLEMENTED |
| Complete partial fan-out recovery guarantee | No complete recovery protocol | — | NOT VERIFIED |

### 5.1. Transaction boundary

Each participant is processed through an individual `CharacterExperiencePipeline.process_experience()` transaction.

Consequently:

- one character's experience is atomic;
- participants are processed sequentially;
- an already committed participant transaction is not automatically rolled back if a later participant fails;
- the complete multi-character event is not one atomic transaction.

The current architecture must not be described as providing event-wide atomicity.

## 6. World Truth and individual information

| Capability | Component | Source file | Status |
|---|---|---|---|
| Objective event representation | `WorldEvent` | `domain/events.py` | IMPLEMENTED / TESTED |
| Append-only event storage | `SQLiteStore` | `storage/sqlite_store.py` | IMPLEMENTED / TESTED |
| Event chronology validation | `SQLiteStore` | `storage/sqlite_store.py` | IMPLEMENTED / TESTED |
| Event hash chain | `SQLiteStore` | `storage/sqlite_store.py` | IMPLEMENTED / TESTED |
| Individual perception records | `PerceptionRecord` | `domain/perception.py` | IMPLEMENTED / TESTED |
| Role-dependent perception rules | `EventInterpretationPolicy` | `event_interpretation_policy.py` | IMPLEMENTED / TESTED |
| Explicit perception source | `PerceptionSource` | `domain/perception.py` | IMPLEMENTED / TESTED |
| Character-scoped knowledge API | No complete implementation | — | NOT IMPLEMENTED |
| Enforced knowledge access boundary | No complete implementation | — | NOT IMPLEMENTED |
| Full provenance for testimony and documents | No complete implementation | — | NOT IMPLEMENTED |
| Belief formation and revision | No integrated implementation | — | NOT IMPLEMENTED |

### 6.1. Information isolation boundary

Individual perception records are implemented.

However, the current storage API exposes methods that return complete `WorldEvent` objects. There is no complete character-scoped knowledge interface that guarantees access only to information available to a particular character.

This is an unresolved architectural gap.

The absence of such an interface does not by itself establish that an active information leak occurs in a currently integrated LLM runtime. A complete LLM Cognitive Runtime is not yet integrated.

## 7. Memory subsystem

| Capability | Component | Source file | Status |
|---|---|---|---|
| Individual memory traces | `MemoryEngine` | `memory/engine.py` | IMPLEMENTED / TESTED |
| Event-to-trace association | Memory trace persistence | `memory/engine.py` | IMPLEMENTED / TESTED |
| Character-specific retrieval | `MemoryEngine.recall()` | `memory/engine.py` | IMPLEMENTED / TESTED |
| Salience and confidence scoring | Memory scoring | `memory/scoring.py` | IMPLEMENTED / TESTED |
| Role and source weighting | Memory scoring | `memory/scoring.py` | IMPLEMENTED / TESTED |
| Temporal decay | Memory scoring | `memory/scoring.py` | IMPLEMENTED / TESTED |
| Context-sensitive retrieval | Memory scoring | `memory/scoring.py` | IMPLEMENTED / TESTED |
| Deterministic retrieval ordering | Memory scoring | `memory/scoring.py` | IMPLEMENTED / TESTED |
| Persistence after restart | SQLite-backed memory | `storage/sqlite_store.py` | EXPERIMENTALLY VALIDATED within EXP-001 |
| Memory influence on a separate decision runner | EXP-001 runner | `src/vita_nps11/experiments/` | EXPERIMENTALLY VALIDATED within EXP-001 |
| Automatic memory-driven proposal generation in main pipeline | No integrated implementation | — | NOT IMPLEMENTED |
| Semantic memory consolidation | No complete implementation | — | NOT IMPLEMENTED |
| Procedural memory subsystem | No complete implementation | — | NOT IMPLEMENTED |
| Autobiographical memory subsystem | No complete implementation | — | NOT IMPLEMENTED |

### 7.1. Memory model boundary

The current memory scoring model is:

`S = I × C × R × O × D × K`

Where:

- `I` — salience;
- `C` — confidence;
- `R` — role weight;
- `O` — source weight;
- `D` — temporal decay;
- `K` — context factor.

These are configurable prototype parameters. They must not be presented as empirically established constants of human memory.

## 8. Consequence and effect processing

| Capability | Component | Source file | Main pipeline integration | Status |
|---|---|---|---|---|
| Consequence representation | `ConsequenceProposal` / `ConsequenceRecord` | `domain/consequences.py` | Yes | IMPLEMENTED / TESTED |
| Consequence validation | `ConsequenceEngine` | `consequence_engine.py` | Yes | IMPLEMENTED / TESTED |
| Consequence persistence | SQLite storage | `storage/sqlite_store.py` | Yes | IMPLEMENTED / TESTED |
| Consequence context preparation | `ConsequenceContextBuilder` | `consequence_context.py` | No | IMPLEMENTED / NOT INTEGRATED |
| Typed effect representation | Effect domain models | `domain/consequence_effects.py` | Yes | IMPLEMENTED / TESTED |
| Effect resolution | `ConsequenceEffectResolver` | `consequence_effect_resolver.py` | Yes | IMPLEMENTED / TESTED |
| Effect validation | `ConsequenceEffectEngine` | `consequence_effect_engine.py` | Yes | IMPLEMENTED / TESTED |
| State transition | `CharacterStateTransitionEngine` | `domain/character_state_transition.py` | Yes | IMPLEMENTED / TESTED |
| Effect idempotency | `SQLiteCharacterStateStore` | `storage/character_state_store.py` | Yes | IMPLEMENTED / TESTED |
| Separate effect storage | `SQLiteEffectStore` | `storage/consequence_effect_store.py` | No | IMPLEMENTED / NOT INTEGRATED |

### 8.1. Separate effect store

`SQLiteEffectStore` is a separate implementation and is not the effect persistence mechanism used by the main experience pipeline.

The nested transaction defect in `SQLiteEffectStore.add_consequence_effect()` was addressed as AUD-002 and passed the reported regression and workflow verification.

The existence of this store must not be confused with integration into `CharacterExperiencePipeline`.

## 9. Persistence, atomicity and temporal integrity

| Capability | Component | Source file | Status |
|---|---|---|---|
| SQLite persistence | `SQLiteStore` | `storage/sqlite_store.py` | IMPLEMENTED / TESTED |
| Nested transaction support in main store | `SQLiteStore.transaction()` | `storage/sqlite_store.py` | IMPLEMENTED / TESTED |
| Single-character experience atomicity | `CharacterExperiencePipeline` | `character_experience_pipeline.py` | EXPERIMENTALLY VALIDATED within EXP-003 |
| Effect application idempotency | `SQLiteCharacterStateStore` | `storage/character_state_store.py` | IMPLEMENTED / TESTED |
| Stale state protection | `SQLiteCharacterStateStore` | `storage/character_state_store.py` | IMPLEMENTED / TESTED |
| Event hash chain | `SQLiteStore` | `storage/sqlite_store.py` | IMPLEMENTED / TESTED |
| Event chronology validation | `SQLiteStore` | `storage/sqlite_store.py` | IMPLEMENTED / TESTED |
| Late event rejection | `SQLiteStore` | `storage/sqlite_store.py` | IMPLEMENTED / TESTED |
| Late event replay | No implementation | — | NOT IMPLEMENTED |
| Atomic multi-character event | No implementation | — | NOT IMPLEMENTED |
| Independent-connection stress verification | No sufficient test evidence | — | NOT VERIFIED |

### 9.1. Event chronology

The current event ledger enforces chronological insertion.

A late event that violates the existing chronology policy is rejected. This is a controlled rejection, not a replay mechanism.

The hash chain provides integrity checking within the stored chain. It does not independently provide an external trusted anchor against malicious replacement of the entire database.

## 10. LLM provider boundary

| Capability | Component | Source file | Status |
|---|---|---|---|
| Provider interface | `LLMProvider` | `providers/base.py` | IMPLEMENTED / TESTED |
| Ollama adapter | `OllamaProvider` | `providers/ollama.py` | IMPLEMENTED / TESTED |
| Provider response representation | `GenerationResult` | `providers/base.py` | IMPLEMENTED / TESTED |
| Provider integrated into main C3A decision cycle | No implementation | — | NOT IMPLEMENTED |
| Autonomous goal generation | No implementation | — | NOT IMPLEMENTED |
| Autonomous planning | No implementation | — | NOT IMPLEMENTED |
| Autonomous action execution | No implementation | — | NOT IMPLEMENTED |
| Complete LLM access boundary | No implementation | — | NOT IMPLEMENTED |

The provider abstraction establishes an adapter interface. It does not establish an integrated Cognitive Runtime.

LLM integration must preserve the separation between suggestions produced by a model and authoritative changes to the world, event ledger, memory and character state.

## 11. Architecture gaps and engineering dependencies

The following gaps remain relevant to the next engineering stages.

| ID | Area | Current condition | Required engineering work |
|---|---|---|---|
| GAP-001 | Character knowledge isolation | Individual perception exists, but no complete character-scoped knowledge API | Define access boundary and negative access tests |
| GAP-002 | Memory-to-decision integration | Recall exists, but proposals are externally supplied | Define the Cognitive Runtime ↔ C3A contract |
| GAP-003 | Multi-character atomicity | Each character is atomic separately | Define event-level transaction or recovery semantics |
| GAP-004 | Late event replay | Late events are rejected | Define replay policy and authoritative event-log semantics |
| GAP-005 | Provenance | Source types exist, but source references and full derivation chain are absent | Implement provenance records and source references |
| GAP-006 | Concurrent connections | SQLite protections exist, but stress verification is insufficient | Add multi-connection tests and retry policy |
| GAP-007 | Consequence context integration | Builder exists but is not called by main runtime | Decide whether and how to integrate it |
| GAP-008 | Separate effect store | Store exists independently; nested transaction defect AUD-002 is resolved | Clarify its architectural role and whether integration is required |
| GAP-009 | LLM Cognitive Runtime | Provider adapter exists without integrated cognitive cycle | Define permissions and integration contract first |
| GAP-010 | Partial fan-out recovery | Later participant failure can follow earlier commits | Add fault-injection and recovery tests |

## 12. Engineering audit status

The following implementation audits have been closed with regression tests and reported GitHub Actions verification.

| Audit ID | Component | Defect addressed | Verification evidence | Status |
|---|---|---|---|---|
| AUD-001 | `EventToStateRuntime` | External `context_tags` forwarding | Tests #139, #140; EXP-001 #91, #92 | CLOSED / VERIFIED |
| AUD-002 | `SQLiteEffectStore` | Nested transaction failure in `add_consequence_effect()` | Tests #142, #143; EXP-001 #93, #94 | CLOSED / VERIFIED |
| AUD-003 | `PerceptionRecord` | Insufficient `context_tags` validation | Tests #144, #145; EXP-001 #95, #96 | CLOSED / VERIFIED |
| AUD-004 | `PerceptionRecord` | Insufficient `subject_character_id` validation | Tests #146, #147; EXP-001 #97, #98 | CLOSED / VERIFIED |
| AUD-005 | `WorldEvent` | Insufficient `participants` validation | Tests #151; EXP-001 #102 | CLOSED / VERIFIED |

AUD-005 required correction after intermediate unsuccessful workflow runs. The final reported state passed both workflows.

The audit sequence AUD-001 through AUD-005 is closed. This does not close the broader architectural gaps listed in Section 11.

## 13. Experiment coverage

| Experiment | Subject | What it verifies | What it does not establish |
|---|---|---|---|
| EXP-001 | Consequence and memory persistence | Memory persistence, retrieval and a defined memory-influenced decision scenario | Autonomous decision-making in the main runtime |
| EXP-002 | Causal conflict integrity | Causal integrity under the experiment's defined conflict scenarios | General event replay or full social simulation |
| EXP-003 | Atomic experience processing | Atomicity of one character's complete experience pipeline | Atomicity across all participants of one event |
| EXP-004 | Temporal continuity of character experience | Planned restart continuity, causal links, controlled late-event rejection and contradictory record preservation | Belief revision, late-event replay or autonomous cognition |

EXP-004 specification is located at:

`experiments/EXP-004/SPEC.md`

Its implementation and experimental results are separate deliverables. The existence of the specification does not mean that EXP-004 has already been executed.

## 14. Current integration summary

| Capability | Implementation | Automated tests | Experiment evidence | Overall status |
|---|---|---|---|---|
| World event ledger | Yes | Yes | Partial | IMPLEMENTED / TESTED |
| Individual perception | Yes | Yes | Runtime scenarios | IMPLEMENTED / TESTED |
| Character-specific memory | Yes | Yes | EXP-001 | EXPERIMENTALLY VALIDATED within EXP-001 |
| Memory retrieval | Yes | Yes | EXP-001 | EXPERIMENTALLY VALIDATED within EXP-001 |
| Memory-driven decision | Separate runner | Yes | EXP-001 | EXPERIMENTALLY VALIDATED within EXP-001 |
| Main pipeline consequence processing | Yes | Yes | EXP-003 | IMPLEMENTED / TESTED |
| Typed effects and state transitions | Yes | Yes | EXP-003 | IMPLEMENTED / TESTED |
| Single-character atomic experience | Yes | Yes | EXP-003 | EXPERIMENTALLY VALIDATED within EXP-003 |
| Multi-character sequential processing | Yes | Yes | No separate fault-injection experiment | IMPLEMENTED / TESTED |
| Multi-character event atomicity | No | No | No | NOT IMPLEMENTED |
| Knowledge isolation | Partial | Partial | No | PARTIALLY IMPLEMENTED |
| Provenance chain | Partial | Partial | No | PARTIALLY IMPLEMENTED |
| Late event replay | No | No | No | NOT IMPLEMENTED |
| LLM provider adapter | Yes | Yes | No | IMPLEMENTED / NOT INTEGRATED |
| LLM Cognitive Runtime | No | No | No | NOT IMPLEMENTED |
| Autonomous goals and planning | No | No | No | NOT IMPLEMENTED |
| Autonomous social simulation | No | No | No | NOT IMPLEMENTED |

## 15. Engineering sequence

The current engineering baseline is based on the completed AUD-001 through AUD-005 fixes and their reported GitHub Actions verification.

The next engineering sequence is:

1. Synchronize this integration matrix with the verified implementation state.
2. Implement a minimal Access Boundary for character-scoped information access, including negative access tests.
3. Implement a minimal Provenance Chain for information sources and derivations.
4. Implement EXP-004 with a reproducible runner, deterministic scenarios, result files and automated tests.
5. Prepare `docs/EXP-004_REPORT.md` from actual execution results.

The Access Boundary and Provenance Chain must remain explicit architectural components. They must not be treated as implemented merely because their specifications or interfaces exist.

EXP-004 remains a specification draft until its runner, scenarios, tests and actual results are completed.

No Cognitive Runtime expansion is authorized by this sequence.

No claim of autonomous cognition, human-like subjective experience or consciousness is made.

## 16. Change control

This document describes the current verified implementation baseline.

Whenever implementation changes materially affect component integration:

- update the relevant matrix row;
- identify the source file and test evidence;
- distinguish implementation from experimental validation;
- retain unresolved gaps explicitly;
- do not mark a capability complete solely because a new class or interface exists.

A status may be promoted to `EXPERIMENTALLY VALIDATED` only when a defined experiment has been executed and its results are available.

A status may be promoted to `TESTED` only when automated test evidence exists.

---

**End of document.**
