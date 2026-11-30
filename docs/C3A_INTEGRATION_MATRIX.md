[Uploading C3A_INTEGRATION_MATRIX.md…]()
# C3A INTEGRATION MATRIX

**Project:** VITA-NPS11\
**Architecture:** C3A --- Consequence-Centered Character Architecture\
**Document:** C3A Integration Matrix\
**Version:** 1.2\
**Status:** Engineering Baseline\
**Author:** Хальвита Евгений Александрович (HALVITA)\
**Updated:** 2026-12-01

------------------------------------------------------------------------

## 1. Purpose

This document describes the actual implementation and integration status
of C3A components in VITA-NPS11.

It distinguishes implemented functionality, automated test coverage,
experiment-specific validation, components that are not integrated into
the main runtime, and unresolved architectural gaps.

The presence of a class, interface, module, specification, or standalone
experiment does not by itself establish integration into the main
character experience pipeline.

This matrix describes the verified engineering baseline. It does not
claim that VITA-NPS11 already implements a complete autonomous NPC
cognitive system.

## 2. Scope and evidence

The matrix is based on the repository source, architecture
specifications, regression tests, experiment specifications, and GitHub
Actions results reported by the repository author.

### 2.1. Evidence sources

  ---------------------------------------------------------------------------------------------------------------------
  Evidence                Repository location                                                   Purpose
  ----------------------- --------------------------------------------------------------------- -----------------------
  Architecture audit      `C3A_ARCHITECTURE_AUDIT.md`                                           Component inventory,
                                                                                                defects, architectural
                                                                                                gaps

  Architecture index      `docs/architecture/00_ARCHITECTURE_MASTER_INDEX.md`                   Architecture
                                                                                                documentation entry
                                                                                                point

  System vision           `docs/architecture/01_SYSTEM_VISION_AND_SCOPE.md`                     System purpose and
                                                                                                scope

  Architecture principles `docs/architecture/02_ARCHITECTURAL_PRINCIPLES.md`                    Design constraints

  Global architecture     `docs/architecture/03_GLOBAL_SYSTEM_ARCHITECTURE.md`                  High-level component
                                                                                                structure

  Boundaries and          `docs/architecture/04_SYSTEM_BOUNDARIES_AND_RESPONSIBILITIES.md`      Responsibility
  responsibilities                                                                              separation

  Canonical terminology   `docs/architecture/05_SYSTEM_GLOSSARY_AND_CANONICAL_TERMINOLOGY.md`   Domain terminology

  Character Knowledge     `docs/architecture/06_CHARACTER_KNOWLEDGE_ACCESS_BOUNDARY.md`         Character-scoped
  Access Boundary                                                                               information access
                                                                                                contract

  Provenance Chain        `docs/architecture/07_PROVENANCE_CHAIN.md`                            State-application
                                                                                                provenance contract

  EXP-001                 `experiments/EXP-001_CONSEQUENCE_MEMORY_PERSISTENCE.md`               Memory persistence and
                                                                                                retrieval scenario

  EXP-002                 `experiments/EXP-002_CAUSAL_CONFLICT_INTEGRITY.md`                    Causal conflict
                                                                                                integrity

  EXP-003                 `experiments/EXP-003_ATOMIC_EXPERIENCE_PROCESSING.md`                 Atomic single-character
                                                                                                experience processing

  EXP-004 specification   `experiments/EXP-004/SPEC.md`                                         Temporal continuity
                                                                                                experiment
                                                                                                specification

  Access Boundary tests   `tests/test_character_knowledge_boundary.py`                          KAB-001--KAB-014
                                                                                                regression coverage

  Provenance tests        `tests/test_state_application_provenance.py`                          PROV-001--PROV-016
                                                                                                regression coverage

  Automated tests         `tests/`                                                              Implementation-level
                                                                                                verification
  ---------------------------------------------------------------------------------------------------------------------

### 2.2. Engineering audit verification evidence

AUD-001 through AUD-005 have been addressed with implementation changes
and regression tests.

  ---------------------------------------------------------------------------
  Audit       Area           Relevant     Tests       EXP-001     Final
                             commits      workflow    workflow    status
  ----------- -------------- ------------ ----------- ----------- -----------
  AUD-001     Event context  `817fe8f`,   #139, #140  #91, #92    SUCCESS
              tags           `0148c52`                            
              propagation                                         

  AUD-002     Nested SQLite  `8681527`,   #142, #143  #93, #94    SUCCESS
              transactions   `dd9edcd`                            

  AUD-003     Perception     `52adbb3`,   #144, #145  #95, #96    SUCCESS
              context tags   `a15a646`                            
              validation                                          

  AUD-004     Perception     `b869cc3`,   #146, #147  #97, #98    SUCCESS
              subject        `0cd0f9e`                            
              identifier                                          
              validation                                          

  AUD-005     World event    `1bc29d2`    #151        #102        SUCCESS
              participants                                        
              validation                                          
  ---------------------------------------------------------------------------

AUD-005 had intermediate unsuccessful workflow runs (#149, #150, #100
and #101). The final reported state was verified by Tests #151 and
EXP-001 #102.

These results establish successful execution of the reported workflows.
They do not establish that broader architectural gaps have been
resolved.

### 2.3. Character Knowledge Access Boundary verification

The minimal character-facing access boundary was implemented as an
additive application-layer component.

  -----------------------------------------------------------------------
  Change            Commit            Tests workflow    EXP-001 workflow
  ----------------- ----------------- ----------------- -----------------
  Access Boundary   `8e2708a`         #157 SUCCESS      #103 SUCCESS
  implementation                                        

  Access Boundary   `465d911`         #156 SUCCESS      ---
  specification                                         

  Initial           `f0fb1ac`         #158 SUCCESS      #104 SUCCESS
  regression-test                                       
  addition                                              

  Removal of        `9ad85ea`         #159 SUCCESS      #105 SUCCESS
  obsolete                                              
  duplicate test                                        
  directory                                             

  Final Access      `8ee2ffa`         #160 SUCCESS      #106 SUCCESS
  Boundary test                                         
  state                                                 
  -----------------------------------------------------------------------

The final test module covers KAB-001 through KAB-014. The boundary binds
retrieval to one character identity, projects recalled memory into a
restricted immutable `CharacterKnowledge` representation, and fails
closed if the retrieval layer returns another character's record.

The boundary is an application-level data-access boundary, not a sandbox
against malicious code with unrestricted access to the Python process or
raw storage APIs.

### 2.4. Provenance Chain verification

The downstream state-application provenance implementation was added
incrementally. The final reported commit is `d681017`.

  ------------------------------------------------------------------------------------
  Change                         Commit            Tests workflow    EXP-001 workflow
  ------------------------------ ----------------- ----------------- -----------------
  `StateApplicationProvenance`   `8666f40`         #162 SUCCESS      #107 SUCCESS
  domain model                                                       

  `SQLiteCharacterStateStore`    `621c8c8`         #163 SUCCESS      #108 SUCCESS
  provenance persistence                                             

  Initial provenance regression  `f4abdd4`         #164 SUCCESS      #109 SUCCESS
  tests                                                              

  State-store implementation     `1a13456`         #165 SUCCESS      #110 SUCCESS
  update                                                             

  Character state engine         `ed26369`         #166 SUCCESS      #111 SUCCESS
  integration                                                        

  Experience pipeline            `f789959`         #167 SUCCESS      #112 SUCCESS
  integration                                                        

  Expanded PROV-001--PROV-016    `5ccf700`         #168 SUCCESS      #113 SUCCESS
  coverage                                                           

  Strengthened character-scope   `d681017`         #169 SUCCESS      #114 SUCCESS
  and failed-validation tests                                        
  ------------------------------------------------------------------------------------

The repository author reported both configured workflows successful for
every listed commit. The final reported state is Tests #169 and EXP-001
#114 on `d681017`.

The EXP-001 workflow result is regression-workflow evidence for that
commit. It must not be described as a separate experiment demonstrating
every Provenance Chain property. The direct provenance evidence is the
implementation and PROV-001--PROV-016 test module executed by the Tests
workflow.

## 3. Status definitions

  -----------------------------------------------------------------------
  Status                              Meaning
  ----------------------------------- -----------------------------------
  `IMPLEMENTED`                       Functionality exists in the source
                                      code

  `TESTED`                            Automated tests cover the
                                      functionality

  `EXPERIMENTALLY VALIDATED`          A defined experiment has
                                      demonstrated the functionality
                                      within its stated scenario

  `PARTIALLY IMPLEMENTED`             Some required functionality exists,
                                      but the complete capability is not
                                      provided

  `IMPLEMENTED / NOT INTEGRATED`      A component exists and may have
                                      tests, but is not called by the
                                      main runtime

  `NOT IMPLEMENTED`                   The capability is not implemented
                                      in the current architecture

  `NOT VERIFIED`                      Available evidence is insufficient
                                      to establish the required guarantee
  -----------------------------------------------------------------------

Statuses are capability-specific. A component can be implemented and
tested while the larger system capability that depends on it remains
incomplete.

## 4. Main C3A processing pipeline

The main single-character experience pipeline is:

`WorldEvent → PerceptionRecord / MemoryTrace → ConsequenceRecord → CharacterStateEffect → StateApplication → CharacterState snapshot`

The actual processing is coordinated by
`CharacterExperiencePipeline.process_experience()`.

### 4.1. Main pipeline integration

  -----------------------------------------------------------------------------------------------------------------------------------
  Stage            Component                          Source file                                Main pipeline     Verification
                                                                                                 integration       status
  ---------------- ---------------------------------- ------------------------------------------ ----------------- ------------------
  World event      `WorldEvent`                       `domain/events.py`                         Input to          IMPLEMENTED /
                                                                                                 experience        TESTED
                                                                                                 processing        

  Event            `SQLiteStore`                      `storage/sqlite_store.py`                  Stores            IMPLEMENTED /
  persistence                                                                                    authoritative     TESTED
                                                                                                 event records     

  Individual       `PerceptionRecord`                 `domain/perception.py`                     Supplied to       IMPLEMENTED /
  perception                                                                                     experience        TESTED
                                                                                                 processing        

  Event            `EventInterpretationPolicy`        `event_interpretation_policy.py`           Used by           IMPLEMENTED /
  interpretation                                                                                 multi-character   TESTED
                                                                                                 runtime           

  Memory storage   `MemoryEngine`                     `memory/engine.py`                         Stores individual IMPLEMENTED /
                                                                                                 memory traces     TESTED

  Memory scoring   `MemoryScoring`                    `memory/scoring.py`                        Used during       IMPLEMENTED /
                                                                                                 memory retrieval  TESTED

  Memory retrieval `MemoryEngine.recall()`            `memory/engine.py`                         Called by         IMPLEMENTED /
                                                                                                 experience        TESTED
                                                                                                 pipeline          

  Consequence      `ConsequenceProposal`              `domain/consequences.py`                   Supplied to       IMPLEMENTED /
  proposal                                                                                       pipeline          TESTED
                                                                                                 externally        

  Consequence      Consequence storage                `storage/sqlite_store.py`                  Stores            IMPLEMENTED /
  persistence                                                                                    consequences      TESTED

  Effect           `ConsequenceEffectResolver`        `consequence_effect_resolver.py`           Converts          IMPLEMENTED /
  resolution                                                                                     consequence into  TESTED
                                                                                                 typed effect      

  Effect           `ConsequenceEffectEngine`          `consequence_effect_engine.py`             Validates effect  IMPLEMENTED /
  validation                                                                                     application       TESTED

  State transition `CharacterStateTransitionEngine`   `domain/character_state_transition.py`     Computes state    IMPLEMENTED /
                                                                                                 transition        TESTED

  State            Character state engine             `character_state_engine.py`                Applies validated IMPLEMENTED /
  application                                                                                    state changes     TESTED

  State            `SQLiteCharacterStateStore`        `storage/character_state_store.py`         Persists state    IMPLEMENTED /
  persistence                                                                                    and applied       TESTED
                                                                                                 effects           

  Application      `StateApplicationProvenance`       `domain/state_application_provenance.py`   Records source    IMPLEMENTED /
  provenance                                                                                     lineage and state TESTED
                                                                                                 fingerprints      

  Provenance       `SQLiteCharacterStateStore`        `storage/character_state_store.py`         Persists          IMPLEMENTED /
  persistence                                                                                    provenance        TESTED
                                                                                                 atomically with   
                                                                                                 effect and state  

  Transaction      `SQLiteStore.transaction()`        `storage/sqlite_store.py`                  Wraps one         IMPLEMENTED /
  boundary                                                                                       character         TESTED
                                                                                                 experience        

  Pipeline         `CharacterExperiencePipeline`      `character_experience_pipeline.py`         Coordinates the   IMPLEMENTED /
  orchestration                                                                                  complete sequence TESTED; EXP-003
                                                                                                                   validation for
                                                                                                                   single-character
                                                                                                                   atomicity
  -----------------------------------------------------------------------------------------------------------------------------------

### 4.2. Important pipeline boundary

Memory retrieval is integrated into the main pipeline.

However, retrieved memories are returned as `recalled_memories`. They
are not automatically passed into `ConsequenceEngine` to generate or
revise the `ConsequenceProposal`.

The current processing model is therefore:

`Experience Input → Memory Storage / Retrieval → Externally Supplied Consequence Proposal → Effect → CharacterState`

It is not yet:

`Perception → Memory Interpretation → Deliberation → Decision → Autonomous Consequence Proposal`

This distinction is an architectural boundary, not a claim that memory
retrieval itself is missing.

### 4.3. Provenance scope

The implemented provenance path extends existing lineage:

`WorldEvent → PerceptionRecord / MemoryTrace → ConsequenceRecord → CharacterStateEffect → StateApplication → resulting CharacterState snapshot`

The implementation reuses the existing event, trace and consequence
records. It does not create a second event ledger, memory-trace store or
consequence model.

The application record uses the effect identity as its deterministic
application identity. The provenance record stores the source
identifiers, timezone-aware application timestamp, previous and
resulting state fingerprints, and the resulting snapshot evidence needed
to validate a historical application after later state changes.

The provenance write is performed within the state/effect application
transaction. The experience pipeline's outer transaction preserves the
existing single-character atomicity boundary.

The provenance implementation does not prove that the original
perception or consequence was objectively true or justified.
Fingerprints identify serialized state content; they are not
cryptographic signatures or protection against a privileged attacker who
can rewrite the database and recompute hashes.

Legacy applied effects without provenance remain explicitly incomplete.
The implementation does not fabricate historical source records for
them.

## 5. Multi-character runtime

  --------------------------------------------------------------------------------------------------------
  Capability          Component                     Source file                          Status
  ------------------- ----------------------------- ------------------------------------ -----------------
  Multi-character     `EventToStateRuntime`         `event_to_state_runtime.py`          IMPLEMENTED /
  event processing                                                                       TESTED

  Role-dependent      `EventInterpretationPolicy`   `event_interpretation_policy.py`     IMPLEMENTED /
  interpretation                                                                         TESTED

  Individual          Runtime policy processing     `event_to_state_runtime.py`          IMPLEMENTED /
  perception                                                                             TESTED
  generation                                                                             

  Individual          Runtime policy processing     `event_to_state_runtime.py`          IMPLEMENTED /
  consequence                                                                            TESTED
  proposals                                                                              

  Stable trace and    Runtime identifier generation `event_to_state_runtime.py`          IMPLEMENTED /
  consequence                                                                            TESTED
  identifiers                                                                            

  Sequential          `EventToStateRuntime`         `event_to_state_runtime.py`          IMPLEMENTED /
  participant                                                                            TESTED
  processing                                                                             

  Per-character       `SQLiteCharacterStateStore`   `storage/character_state_store.py`   IMPLEMENTED /
  state-application                                                                      TESTED
  provenance                                                                             

  Event-wide          No integrated implementation  ---                                  NOT IMPLEMENTED
  atomicity across                                                                       
  participants                                                                           

  Complete partial    No complete recovery protocol ---                                  NOT VERIFIED
  fan-out recovery                                                                       
  guarantee                                                                              
  --------------------------------------------------------------------------------------------------------

### 5.1. Transaction boundary

Each participant is processed through an individual
`CharacterExperiencePipeline.process_experience()` transaction.

Consequently:

-   one character's experience is atomic;
-   participants are processed sequentially;
-   an already committed participant transaction is not automatically
    rolled back if a later participant fails;
-   the complete multi-character event is not one atomic transaction.

The current architecture must not be described as providing event-wide
atomicity.

## 6. World Truth and individual information

  ---------------------------------------------------------------------------------------------------------------
  Capability           Component                            Source file                         Status
  -------------------- ------------------------------------ ----------------------------------- -----------------
  Objective event      `WorldEvent`                         `domain/events.py`                  IMPLEMENTED /
  representation                                                                                TESTED

  Append-only event    `SQLiteStore`                        `storage/sqlite_store.py`           IMPLEMENTED /
  storage                                                                                       TESTED

  Event chronology     `SQLiteStore`                        `storage/sqlite_store.py`           IMPLEMENTED /
  validation                                                                                    TESTED

  Event hash chain     `SQLiteStore`                        `storage/sqlite_store.py`           IMPLEMENTED /
                                                                                                TESTED

  Individual           `PerceptionRecord`                   `domain/perception.py`              IMPLEMENTED /
  perception records                                                                            TESTED

  Role-dependent       `EventInterpretationPolicy`          `event_interpretation_policy.py`    IMPLEMENTED /
  perception rules                                                                              TESTED

  Explicit perception  `PerceptionSource`                   `domain/perception.py`              IMPLEMENTED /
  source                                                                                        TESTED

  Character-scoped     `CharacterKnowledge`                 `character_knowledge_boundary.py`   IMPLEMENTED /
  knowledge projection                                                                          TESTED

  Bound character      `CharacterKnowledgeAccessBoundary`   `character_knowledge_boundary.py`   IMPLEMENTED /
  retrieval interface                                                                           TESTED

  Cross-character      `KnowledgeBoundaryViolation`         `character_knowledge_boundary.py`   IMPLEMENTED /
  ownership violation                                                                           TESTED
  detection                                                                                     

  Full provenance for  No complete implementation           ---                                 NOT IMPLEMENTED
  testimony/document                                                                            
  transmission                                                                                  

  Belief formation and No integrated implementation         ---                                 NOT IMPLEMENTED
  revision                                                                                      
  ---------------------------------------------------------------------------------------------------------------

### 6.1. Information isolation boundary

The minimal `CharacterKnowledgeAccessBoundary` is implemented and
tested.

The boundary is constructed for one character identity. Its public
`recall()` method does not accept a replacement character ID. It
delegates to `MemoryEngine.recall()` for the bound identity and projects
results into immutable `CharacterKnowledge` items without exposing
`event_id`, `WorldEvent`, `StoredEvent`, or raw storage handles.

The boundary verifies returned ownership and fails closed if the
retrieval layer returns another character's record. Tests KAB-001
through KAB-014 cover the specified behavior.

This is an application-level data-minimization boundary. It is not a
security sandbox: trusted code with unrestricted process access can
still call infrastructure storage APIs directly, and a host can still
pass the wrong boundary object to a consumer. The repository does not
yet have a complete LLM Cognitive Runtime whose entire information path
is enforced by this boundary.

## 7. Memory subsystem

  ------------------------------------------------------------------------------------------------
  Capability           Component                 Source file                     Status
  -------------------- ------------------------- ------------------------------- -----------------
  Individual memory    `MemoryEngine`            `memory/engine.py`              IMPLEMENTED /
  traces                                                                         TESTED

  Event-to-trace       Memory trace persistence  `memory/engine.py`              IMPLEMENTED /
  association                                                                    TESTED

  Character-specific   `MemoryEngine.recall()`   `memory/engine.py`              IMPLEMENTED /
  retrieval                                                                      TESTED

  Salience and         Memory scoring            `memory/scoring.py`             IMPLEMENTED /
  confidence scoring                                                             TESTED

  Role and source      Memory scoring            `memory/scoring.py`             IMPLEMENTED /
  weighting                                                                      TESTED

  Temporal decay       Memory scoring            `memory/scoring.py`             IMPLEMENTED /
                                                                                 TESTED

  Context-sensitive    Memory scoring            `memory/scoring.py`             IMPLEMENTED /
  retrieval                                                                      TESTED

  Deterministic        Memory scoring            `memory/scoring.py`             IMPLEMENTED /
  retrieval ordering                                                             TESTED

  Persistence after    SQLite-backed memory      `storage/sqlite_store.py`       EXPERIMENTALLY
  restart                                                                        VALIDATED within
                                                                                 EXP-001

  Memory influence on  EXP-001 runner            `src/vita_nps11/experiments/`   EXPERIMENTALLY
  a separate decision                                                            VALIDATED within
  runner                                                                         EXP-001

  Automatic            No integrated             ---                             NOT IMPLEMENTED
  memory-driven        implementation                                            
  proposal generation                                                            
  in main pipeline                                                               

  Semantic memory      No complete               ---                             NOT IMPLEMENTED
  consolidation        implementation                                            

  Procedural memory    No complete               ---                             NOT IMPLEMENTED
  subsystem            implementation                                            

  Autobiographical     No complete               ---                             NOT IMPLEMENTED
  memory subsystem     implementation                                            
  ------------------------------------------------------------------------------------------------

### 7.1. Memory model boundary

The current memory scoring model is:

`S = I × C × R × O × D × K`

Where:

-   `I` --- salience;
-   `C` --- confidence;
-   `R` --- role weight;
-   `O` --- source weight;
-   `D` --- temporal decay;
-   `K` --- context factor.

These are configurable prototype parameters. They must not be presented
as empirically established constants of human memory.

## 8. Consequence and effect processing

  -------------------------------------------------------------------------------------------------------------------------------
  Capability          Component                          Source file                                Main pipeline  Status
                                                                                                    integration    
  ------------------- ---------------------------------- ------------------------------------------ -------------- --------------
  Consequence         `ConsequenceProposal` /            `domain/consequences.py`                   Yes            IMPLEMENTED /
  representation      `ConsequenceRecord`                                                                          TESTED

  Consequence         `ConsequenceEngine`                `consequence_engine.py`                    Yes            IMPLEMENTED /
  validation                                                                                                       TESTED

  Consequence         SQLite storage                     `storage/sqlite_store.py`                  Yes            IMPLEMENTED /
  persistence                                                                                                      TESTED

  Consequence context `ConsequenceContextBuilder`        `consequence_context.py`                   No             IMPLEMENTED /
  preparation                                                                                                      NOT INTEGRATED

  Typed effect        Effect domain models               `domain/consequence_effects.py`            Yes            IMPLEMENTED /
  representation                                                                                                   TESTED

  Effect resolution   `ConsequenceEffectResolver`        `consequence_effect_resolver.py`           Yes            IMPLEMENTED /
                                                                                                                   TESTED

  Effect validation   `ConsequenceEffectEngine`          `consequence_effect_engine.py`             Yes            IMPLEMENTED /
                                                                                                                   TESTED

  State transition    `CharacterStateTransitionEngine`   `domain/character_state_transition.py`     Yes            IMPLEMENTED /
                                                                                                                   TESTED

  Effect idempotency  `SQLiteCharacterStateStore`        `storage/character_state_store.py`         Yes            IMPLEMENTED /
                                                                                                                   TESTED

  State-application   `StateApplicationProvenance`       `domain/state_application_provenance.py`   Yes            IMPLEMENTED /
  provenance                                                                                                       TESTED

  Separate effect     `SQLiteEffectStore`                `storage/consequence_effect_store.py`      No             IMPLEMENTED /
  storage                                                                                                          NOT INTEGRATED
  -------------------------------------------------------------------------------------------------------------------------------

### 8.1. Separate effect store

`SQLiteEffectStore` is a separate implementation and is not the effect
persistence mechanism used by the main experience pipeline.

The nested transaction defect in
`SQLiteEffectStore.add_consequence_effect()` was addressed as AUD-002
and passed the reported regression and workflow verification.

The existence of this store must not be confused with integration into
`CharacterExperiencePipeline`.

## 9. Persistence, atomicity and temporal integrity

  ----------------------------------------------------------------------------------------------------------------------------------
  Capability                Component                                         Source file                          Status
  ------------------------- ------------------------------------------------- ------------------------------------ -----------------
  SQLite persistence        `SQLiteStore`                                     `storage/sqlite_store.py`            IMPLEMENTED /
                                                                                                                   TESTED

  Nested transaction        `SQLiteStore.transaction()`                       `storage/sqlite_store.py`            IMPLEMENTED /
  support in main store                                                                                            TESTED

  Single-character          `CharacterExperiencePipeline`                     `character_experience_pipeline.py`   EXPERIMENTALLY
  experience atomicity                                                                                             VALIDATED within
                                                                                                                   EXP-003

  Effect application        `SQLiteCharacterStateStore`                       `storage/character_state_store.py`   IMPLEMENTED /
  idempotency                                                                                                      TESTED

  Stale state protection    `SQLiteCharacterStateStore`                       `storage/character_state_store.py`   IMPLEMENTED /
                                                                                                                   TESTED

  Atomic                    `SQLiteCharacterStateStore.apply_effect_once()`   `storage/character_state_store.py`   IMPLEMENTED /
  state/effect/provenance                                                                                          TESTED
  persistence                                                                                                      

  Provenance retrieval and  `SQLiteCharacterStateStore`                       `storage/character_state_store.py`   IMPLEMENTED /
  validation                                                                                                       TESTED

  State snapshot            Provenance serializer                             `storage/character_state_store.py`   IMPLEMENTED /
  fingerprints                                                                                                     TESTED

  Provenance persistence    SQLite provenance table                           `storage/character_state_store.py`   IMPLEMENTED /
  after restart                                                                                                    TESTED

  Event hash chain          `SQLiteStore`                                     `storage/sqlite_store.py`            IMPLEMENTED /
                                                                                                                   TESTED

  Event chronology          `SQLiteStore`                                     `storage/sqlite_store.py`            IMPLEMENTED /
  validation                                                                                                       TESTED

  Late event rejection      `SQLiteStore`                                     `storage/sqlite_store.py`            IMPLEMENTED /
                                                                                                                   TESTED

  Late event replay         No implementation                                 ---                                  NOT IMPLEMENTED

  Atomic multi-character    No implementation                                 ---                                  NOT IMPLEMENTED
  event                                                                                                            

  Independent-connection    No sufficient test evidence                       ---                                  NOT VERIFIED
  stress verification                                                                                              
  ----------------------------------------------------------------------------------------------------------------------------------

### 9.1. Provenance validation coverage

The final provenance regression module identifies PROV-001 through
PROV-016 and covers:

-   valid chain persistence and source-identifier retrieval;
-   character ownership mismatch;
-   consequence-to-trace mismatch;
-   trace-to-event mismatch;
-   effect-to-consequence mismatch during verification;
-   missing source rejection when provenance is required;
-   idempotent retry with identical content;
-   conflicting reuse of an application identity;
-   rollback when provenance persistence fails;
-   deterministic state fingerprints;
-   rejection of a modified resulting state;
-   persistence across database close and reopen;
-   character-scoped provenance retrieval;
-   explicit incomplete status for legacy applications without
    provenance;
-   absence of partial records after failed validation.

The test module includes a combined test for PROV-001/PROV-002. The
PROV-001--PROV-016 identifiers are requirement coverage labels; they do
not imply sixteen separate test functions.

### 9.2. Event chronology

The current event ledger enforces chronological insertion.

A late event that violates the existing chronology policy is rejected.
This is a controlled rejection, not a replay mechanism.

The hash chain provides integrity checking within the stored chain. It
does not independently provide an external trusted anchor against
malicious replacement of the entire database.

## 10. LLM provider boundary

  --------------------------------------------------------------------------------
  Capability        Component            Source file             Status
  ----------------- -------------------- ----------------------- -----------------
  Provider          `LLMProvider`        `providers/base.py`     IMPLEMENTED /
  interface                                                      TESTED

  Ollama adapter    `OllamaProvider`     `providers/ollama.py`   IMPLEMENTED /
                                                                 TESTED

  Provider response `GenerationResult`   `providers/base.py`     IMPLEMENTED /
  representation                                                 TESTED

  Provider          No implementation    ---                     NOT IMPLEMENTED
  integrated into                                                
  main C3A decision                                              
  cycle                                                          

  Autonomous goal   No implementation    ---                     NOT IMPLEMENTED
  generation                                                     

  Autonomous        No implementation    ---                     NOT IMPLEMENTED
  planning                                                       

  Autonomous action No implementation    ---                     NOT IMPLEMENTED
  execution                                                      

  Complete LLM      No implementation    ---                     NOT IMPLEMENTED
  access boundary                                                
  --------------------------------------------------------------------------------

The provider abstraction establishes an adapter interface. It does not
establish an integrated Cognitive Runtime.

LLM integration must preserve the separation between suggestions
produced by a model and authoritative changes to the world, event
ledger, memory and character state.

## 11. Architecture gaps and engineering dependencies

  ----------------------------------------------------------------------------------
  ID                Area                 Current condition     Required engineering
                                                               work
  ----------------- -------------------- --------------------- ---------------------
  GAP-001           Character knowledge  Minimal bound access  Define and enforce
                    isolation            boundary is           integration contract
                                         implemented and       for any future
                                         tested; raw           character-facing
                                         infrastructure APIs   runtime; retain
                                         remain available to   negative access tests
                                         trusted code          

  GAP-002           Memory-to-decision   Recall exists, but    Define the Cognitive
                    integration          proposals are         Runtime ↔ C3A
                                         externally supplied   contract

  GAP-003           Multi-character      Each character is     Define event-level
                    atomicity            atomic separately     transaction or
                                                               recovery semantics

  GAP-004           Late event replay    Late events are       Define replay policy
                                         rejected              and authoritative
                                                               event-log semantics

  GAP-005           Extended provenance  State-application     Add only when a
                                         lineage is            concrete
                                         implemented and       source-transmission
                                         tested; transmission  use case is specified
                                         provenance for        
                                         testimony/documents   
                                         and broader           
                                         derivation graphs are 
                                         not implemented       

  GAP-006           Concurrent           SQLite protections    Add multi-connection
                    connections          exist, but stress     tests and retry
                                         verification is       policy
                                         insufficient          

  GAP-007           Consequence context  Builder exists but is Decide whether and
                    integration          not called by main    how to integrate it
                                         runtime               

  GAP-008           Separate effect      Store exists          Clarify its
                    store                independently; nested architectural role
                                         transaction defect    and whether
                                         AUD-002 is resolved   integration is
                                                               required

  GAP-009           LLM Cognitive        Provider adapter      Define permissions
                    Runtime              exists without        and integration
                                         integrated cognitive  contract first
                                         cycle                 

  GAP-010           Partial fan-out      Later participant     Add fault-injection
                    recovery             failure can follow    and recovery tests
                                         earlier commits       
  ----------------------------------------------------------------------------------

GAP-001 and GAP-005 are no longer wholly unimplemented. Their remaining
scope is stated explicitly above.

## 12. Engineering audit status

The following implementation audits have been closed with regression
tests and reported GitHub Actions verification.

  -------------------------------------------------------------------------------------------------
  Audit ID       Component               Defect addressed             Verification   Status
                                                                      evidence       
  -------------- ----------------------- ---------------------------- -------------- --------------
  AUD-001        `EventToStateRuntime`   External `context_tags`      Tests #139,    CLOSED /
                                         forwarding                   #140; EXP-001  VERIFIED
                                                                      #91, #92       

  AUD-002        `SQLiteEffectStore`     Nested transaction failure   Tests #142,    CLOSED /
                                         in                           #143; EXP-001  VERIFIED
                                         `add_consequence_effect()`   #93, #94       

  AUD-003        `PerceptionRecord`      Insufficient `context_tags`  Tests #144,    CLOSED /
                                         validation                   #145; EXP-001  VERIFIED
                                                                      #95, #96       

  AUD-004        `PerceptionRecord`      Insufficient                 Tests #146,    CLOSED /
                                         `subject_character_id`       #147; EXP-001  VERIFIED
                                         validation                   #97, #98       

  AUD-005        `WorldEvent`            Insufficient `participants`  Tests #151;    CLOSED /
                                         validation                   EXP-001 #102   VERIFIED
  -------------------------------------------------------------------------------------------------

The AUD-001 through AUD-005 audit sequence is closed. This does not
close the broader architectural gaps listed in Section 11.

### 12.1. Access Boundary acceptance status

KAB-001 through KAB-014 are covered by
`tests/test_character_knowledge_boundary.py`.

Final reported workflow evidence: Tests #160 and EXP-001 #106, commit
`8ee2ffa`.

Status: IMPLEMENTED / TESTED within the stated application-level
boundary. This does not prove isolation against malicious in-process
code or every future runtime integration.

### 12.2. Provenance Chain acceptance status

PROV-001 through PROV-016 are covered by
`tests/test_state_application_provenance.py`.

Final reported workflow evidence: Tests #169 and EXP-001 #114, commit
`d681017`.

Status: IMPLEMENTED / TESTED for the specified state-application
provenance scope. EXP-001 workflow success is recorded as CI evidence,
not as an independent experiment validating provenance.

## 13. Experiment coverage

  -------------------------------------------------------------------------
  Experiment        Subject           What it verifies    What it does not
                                                          establish
  ----------------- ----------------- ------------------- -----------------
  EXP-001           Consequence and   Memory persistence, Autonomous
                    memory            retrieval and a     decision-making
                    persistence       defined             in the main
                                      memory-influenced   runtime;
                                      decision scenario   independent
                                                          experimental
                                                          validation of
                                                          Provenance Chain

  EXP-002           Causal conflict   Causal integrity    General event
                    integrity         under the           replay or full
                                      experiment's        social simulation
                                      defined conflict    
                                      scenarios           

  EXP-003           Atomic experience Atomicity of one    Atomicity across
                    processing        character's         all participants
                                      complete experience of one event
                                      pipeline            

  EXP-004           Temporal          Planned restart     Belief revision,
                    continuity of     continuity, causal  late-event replay
                    character         links, controlled   or autonomous
                    experience        late-event          cognition
                                      rejection and       
                                      contradictory       
                                      record preservation 
  -------------------------------------------------------------------------

EXP-004 specification is located at:

`experiments/EXP-004/SPEC.md`

Its implementation and experimental results are separate deliverables.
The existence of the specification does not mean that EXP-004 has
already been executed.

## 14. Current integration summary

  ------------------------------------------------------------------------------------------------
  Capability           Implementation      Automated tests      Experiment        Overall status
                                                                evidence          
  -------------------- ------------------- -------------------- ----------------- ----------------
  World event ledger   Yes                 Yes                  Partial           IMPLEMENTED /
                                                                                  TESTED

  Individual           Yes                 Yes                  Runtime scenarios IMPLEMENTED /
  perception                                                                      TESTED

  Character-specific   Yes                 Yes                  EXP-001           EXPERIMENTALLY
  memory                                                                          VALIDATED within
                                                                                  EXP-001

  Memory retrieval     Yes                 Yes                  EXP-001           EXPERIMENTALLY
                                                                                  VALIDATED within
                                                                                  EXP-001

  Memory-driven        Separate runner     Yes                  EXP-001           EXPERIMENTALLY
  decision                                                                        VALIDATED within
                                                                                  EXP-001

  Main pipeline        Yes                 Yes                  EXP-003           IMPLEMENTED /
  consequence                                                                     TESTED
  processing                                                                      

  Typed effects and    Yes                 Yes                  EXP-003           IMPLEMENTED /
  state transitions                                                               TESTED

  Single-character     Yes                 Yes                  EXP-003           EXPERIMENTALLY
  atomic experience                                                               VALIDATED within
                                                                                  EXP-003

  Multi-character      Yes                 Yes                  No separate       IMPLEMENTED /
  sequential                                                    fault-injection   TESTED
  processing                                                    experiment        

  Multi-character      No                  No                   No                NOT IMPLEMENTED
  event atomicity                                                                 

  Character Knowledge  Yes,                KAB-001--KAB-014     No                IMPLEMENTED /
  Access Boundary      application-level                                          TESTED

  State-application    Yes                 PROV-001--PROV-016   No separate       IMPLEMENTED /
  Provenance Chain                                              experiment        TESTED

  Extended             No                  No                   No                NOT IMPLEMENTED
  testimony/document                                                              
  transmission                                                                    
  provenance                                                                      

  Late event replay    No                  No                   No                NOT IMPLEMENTED

  LLM provider adapter Yes                 Yes                  No                IMPLEMENTED /
                                                                                  NOT INTEGRATED

  LLM Cognitive        No                  No                   No                NOT IMPLEMENTED
  Runtime                                                                         

  Autonomous goals and No                  No                   No                NOT IMPLEMENTED
  planning                                                                        

  Autonomous social    No                  No                   No                NOT IMPLEMENTED
  simulation                                                                      
  ------------------------------------------------------------------------------------------------

## 15. Engineering sequence

The minimal Character Knowledge Access Boundary and state-application
Provenance Chain have implementation and GitHub Actions verification
evidence.

The next engineering stage is:

1.  Implement EXP-004 as a reproducible runner using the existing
    `experiments/EXP-004/SPEC.md`.
2.  Add deterministic scenario definitions and automated tests for
    SC-001, SC-002 and SC-003.
3.  Produce `results/exp004-results.json` and
    `results/EXP-004_REPORT.md` from actual execution.
4.  Review the measured results and update the matrix from evidence.
5.  Only then select the next architecture gap for implementation.

EXP-004 remains unimplemented until its runner, scenarios, tests and
actual results are completed.

No Cognitive Runtime expansion is authorized by this sequence.

No claim of autonomous cognition, human-like subjective experience or
consciousness is made.

## 16. Change control

This document describes the current verified implementation baseline.

Whenever implementation changes materially affect component integration:

-   update the relevant matrix row;
-   identify the source file and test evidence;
-   distinguish implementation from experimental validation;
-   retain unresolved gaps explicitly;
-   do not mark a capability complete solely because a new class or
    interface exists.

A status may be promoted to `EXPERIMENTALLY VALIDATED` only when a
defined experiment has been executed and its results are available.

A status may be promoted to `TESTED` only when automated test evidence
exists.

------------------------------------------------------------------------

**End of document.**
