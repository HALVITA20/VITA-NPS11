# VITA-NPS11 — SYSTEM GLOSSARY AND CANONICAL TERMINOLOGY

**Project:** VITA-NPS11  
**Document ID:** VITA-DOC-005  
**Document version:** 0.1.0  
**Status:** DRAFT  
**Author:** Хальвита Евгений Александрович (HALVITA)  
**Document type:** Canonical Terminology Specification

**Parent documents:**
- VITA-DOC-000 — Architecture Master Index
- VITA-DOC-001 — System Vision and Scope
- VITA-DOC-002 — Architectural Principles
- VITA-DOC-003 — Global System Architecture
- VITA-DOC-004 — System Boundaries and Responsibilities

---

# 1. Document Purpose

This document establishes the canonical terminology of VITA-NPS11.

It defines the meaning of key architectural concepts, subsystem names, technical terms, abbreviations, and domain-specific expressions.

Its purpose is to ensure that all project documentation, architecture specifications, data schemas, interfaces, implementation modules, experiments, and research publications use consistent terminology.

The glossary is normative for project documentation.

A term defined here MUST retain its established meaning unless an explicit terminology revision is approved.

This document is intended to evolve as the architecture becomes more detailed.

New terms must be added when they represent a meaningful architectural concept rather than a temporary implementation detail.

# 2. Terminology Rules

## 2.1 Canonical Names

Every major concept SHOULD have:

- One canonical English name.
- One stable abbreviation where useful.
- One precise definition.
- A clearly defined scope.
- Explicit relationships to other concepts.
- A distinction from similar concepts.

## 2.2 English as the Canonical Technical Language

English names are used as canonical identifiers for:

- Architecture documents.
- Component names.
- Interface names.
- Schema names.
- Event names.
- Code symbols.
- Technical specifications.

Russian explanations may be used in discussions, explanatory documentation, and research texts.

The English canonical term must remain identifiable.

## 2.3 Abbreviation Rules

An abbreviation MUST be introduced with its full canonical name at first use in a document.

Abbreviations MUST NOT be reused for unrelated concepts.

## 2.4 Conceptual and Implementation Terminology

A conceptual architectural term does not automatically define a software class, database table, API endpoint, or runtime service.

For example, `Social Context Field` is an architectural concept.

Its implementation may eventually consist of multiple components and data structures.

## 2.5 Terminology Changes

If a canonical term is renamed or redefined:

1. The previous term must be recorded.
2. The reason for the change must be documented.
3. A replacement term must be specified.
4. Affected documents must be identified.
5. Existing identifiers must remain stable unless a separate migration is approved.

# 3. System Identity Terms

## 3.1 VITA-NPS11

**Canonical name:** VITA-NPS11

**Definition:**

An independent research and engineering platform for autonomous digital characters and persistent, evolving simulated worlds.

VITA-NPS11 encompasses the architecture, subsystems, interfaces, experiments, implementation, and evaluation processes required to develop such environments.

## 3.2 ADCE

**Canonical name:** Autonomous Digital Character Engineering

**Abbreviation:** ADCE

**Russian description:** Инженерия автономных цифровых персонажей.

**Definition:**

A proposed research and engineering direction concerned with the design, implementation, integration, and evaluation of persistent autonomous digital characters operating within interactive environments.

ADCE is a working disciplinary framing of the project's research direction.

It is not presented as an already established academic discipline.

## 3.3 Autonomous Digital Character

**Canonical name:** Autonomous Digital Character

**Definition:**

A persistent computational entity with an identifiable identity, internal state, information access boundaries, accumulated experience, goals, and the ability to select and initiate actions within an environment.

Autonomy is bounded by the entity's capabilities, world rules, and system constraints.

The term does not imply consciousness, subjective experience, or biological personhood.

## 3.4 Persistent World

**Canonical name:** Persistent World

**Definition:**

A simulated environment whose relevant state and consequences continue across multiple player interactions, processing cycles, and runtime sessions.

The world may continue selected processes when the player is not directly observing them.

## 3.5 Autonomous Simulation

**Canonical name:** Autonomous Simulation

**Definition:**

A simulation in which entities and systems can undergo state transitions and produce consequences without requiring direct player instruction for every individual operation.

## 3.6 Entity

**Canonical name:** Entity

**Definition:**

An identifiable object, actor, group, location, or other domain element represented within the simulation.

An entity may have persistent identity, state, capabilities, and relationships depending on its type.

# 4. Character Domain Terms

## 4.1 Character Entity

**Canonical name:** Character Entity

**Definition:**

A persistent identifiable entity representing a digital character within VITA-NPS11.

It may contain or reference identity, state, cognition, memory, knowledge, motivation, goals, relationships, and capabilities.

A Character Entity is a logical architectural concept, not necessarily one physical database record.

## 4.2 Character Identity

**Canonical name:** Character Identity

**Definition:**

The persistent identity representation that allows a character to remain the same identifiable entity across state changes, runtime reconstruction, and model replacement.

Identity must not be equated with temporary internal state.

## 4.3 Character State

**Canonical name:** Character State

**Definition:**

The current representation of a character's internal and operational condition.

It may include persistent attributes, temporary conditions, active processing status, and other state owned by designated subsystems.

## 4.4 Character Lifecycle

**Canonical name:** Character Lifecycle

**Definition:**

The sequence of operational states through which a character passes, including initialization, activation, suspension, recovery, and termination.

Lifecycle state is distinct from identity and existence in the simulated world.

## 4.5 Full Character Entity

**Canonical name:** Full Character Entity

**Definition:**

A character representation with sufficiently rich identity, state, memory, goals, and social capabilities to support persistent individual behavior.

It is intended for significant characters whose actions and relationships matter to the simulated world.

## 4.6 Ambient Entity

**Canonical name:** Ambient Entity

**Definition:**

A lower-complexity entity used for background activity or environmental population representation.

An Ambient Entity may use reduced processing and simplified state.

It must not be represented as possessing capabilities or persistent history that have not actually been implemented.

## 4.7 Character Capability

**Canonical name:** Character Capability

**Definition:**

An explicitly defined ability or permission determining which operations a character may attempt within its environment.

Examples include movement, communication, interaction, possession, combat, and access to particular resources.

A proposed action must not exceed the character's authorized capabilities.

# 5. Cognition and Perception Terms

## 5.1 Perception

**Canonical name:** Perception

**Definition:**

The process by which a character obtains information from its environment, interactions, and authorized information channels.

Perception determines information accessibility, not objective truth or complete understanding.

## 5.2 Observation

**Canonical name:** Observation

**Definition:**

A recorded or transient representation of information made accessible to a character through perception.

An observation may be incomplete, ambiguous, or inaccurate.

## 5.3 Individual Cognition

**Canonical name:** Individual Cognition

**Definition:**

The processes through which an individual character interprets accessible information using its own identity, state, experience, knowledge, beliefs, and goals.

## 5.4 Interpretation

**Canonical name:** Interpretation

**Definition:**

A character-specific assessment of the meaning or significance of available information.

Different characters may interpret the same observation differently.

## 5.5 Inference

**Canonical name:** Inference

**Definition:**

A conclusion generated from available evidence, existing knowledge, assumptions, and reasoning.

An inference is not automatically an established fact.

## 5.6 Belief

**Canonical name:** Belief

**Definition:**

A proposition that a character currently considers true or sufficiently plausible.

Beliefs may have confidence levels, supporting evidence, and revision history.

## 5.7 Knowledge

**Canonical name:** Knowledge

**Definition:**

Information represented as available to a character within its individual informational state.

Knowledge may contain verified, partially verified, or uncertain information according to its provenance and confidence.

For VITA-NPS11, knowledge is not equivalent to objective world truth.

## 5.8 Uncertainty

**Canonical name:** Uncertainty

**Definition:**

The explicit representation of incomplete information, ambiguous evidence, insufficient confidence, or unresolved alternatives.

Unknown information must not be silently converted into certainty.

## 5.9 Cognitive Context

**Canonical name:** Cognitive Context

**Definition:**

The collection of relevant information assembled for an individual cognitive operation.

It may include observations, retrieved memories, active beliefs, goals, social conditions, and task constraints.

Cognitive Context is individual and task-dependent.

It is not identical to Shared Social Context.

# 6. Memory and Experience Terms

## 6.1 Memory

**Canonical name:** Memory

**Definition:**

A persistent or temporary representation of information retained by a character for future retrieval and use.

Memory may contain references to events, observations, interactions, interpretations, and other experiences.

## 6.2 Experience

**Canonical name:** Experience

**Definition:**

An event or sequence of interactions that contributes to a character's accumulated informational and behavioral history.

Experience may influence memory, beliefs, motivation, relationships, and future decisions.

## 6.3 Episodic Memory

**Canonical name:** Episodic Memory

**Definition:**

A memory representation of a particular event or sequence of events associated with a specific context.

## 6.4 Social Memory

**Canonical name:** Social Memory

**Definition:**

A memory representation concerning interactions, relationships, social events, and information about other entities.

## 6.5 Semantic Memory

**Canonical name:** Semantic Memory

**Definition:**

A representation of generalized knowledge, concepts, facts, and relationships between concepts.

It may be derived from repeated experiences or acquired information.

## 6.6 Consequence Memory

**Canonical name:** Consequence Memory

**Definition:**

A memory representation connecting actions or events with their experienced outcomes.

It supports the use of accumulated consequences in future decisions.

## 6.7 Memory Retrieval

**Canonical name:** Memory Retrieval

**Definition:**

The process of identifying and returning memories relevant to a specific task or context.

## 6.8 Memory Consolidation

**Canonical name:** Memory Consolidation

**Definition:**

The process of reorganizing, compressing, associating, or otherwise transforming stored memory representations while preserving required information and traceability.

## 6.9 Memory Provenance

**Canonical name:** Memory Provenance

**Definition:**

Metadata describing the origin of a memory and the information or experience from which it was formed.

## 6.10 World Event Ledger

**Canonical name:** World Event Ledger

**Abbreviation:** WEL

**Definition:**

The canonical record of objective events accepted by the world simulation.

It represents the history of the simulated world rather than the individual recollections of its characters.

## 6.11 Memory–Event Separation

**Canonical name:** Memory–Event Separation

**Definition:**

The architectural distinction between objective world event records and individual character memory representations.

A character memory may reference an event but must not become its authoritative record.

# 7. Motivation and Decision Terms

## 7.1 Motivation

**Canonical name:** Motivation

**Definition:**

An internal factor that influences what a character considers desirable, necessary, important, or worth pursuing.

## 7.2 Need

**Canonical name:** Need

**Definition:**

A condition or requirement that may influence a character's motivation and behavior.

## 7.3 Drive

**Canonical name:** Drive

**Definition:**

A persistent or recurring motivational tendency that influences behavior across multiple situations.

## 7.4 Goal

**Canonical name:** Goal

**Definition:**

A represented desired outcome that a character or collective entity may attempt to achieve.

A goal has a lifecycle and may be active, blocked, completed, suspended, or abandoned.

## 7.5 Goal Dependency

**Canonical name:** Goal Dependency

**Definition:**

A defined relationship in which the progress or completion of one goal depends on another goal or condition.

## 7.6 Decision

**Canonical name:** Decision

**Definition:**

A selected or proposed course of action resulting from evaluating goals, information, constraints, and available alternatives.

## 7.7 Action Proposal

**Canonical name:** Action Proposal

**Definition:**

A non-authoritative request describing an action that an entity intends to attempt.

It must be evaluated before execution.

## 7.8 Action

**Canonical name:** Action

**Definition:**

An authorized operation or attempted operation initiated by an entity within the simulation.

An action may succeed, fail, be rejected, or be cancelled.

## 7.9 Action Validation

**Canonical name:** Action Validation

**Definition:**

The process of checking whether a proposed action satisfies capability, permission, world, and other applicable constraints.

## 7.10 Action Consequence

**Canonical name:** Action Consequence

**Definition:**

A state change or event resulting from an executed action.

A consequence must be supported by an accepted execution result.

# 8. Social Simulation Terms

## 8.1 Social Context Field

**Canonical name:** Social Context Field

**Abbreviation:** SCF

**Definition:**

A shared representation of a social situation affecting a defined set of entities within a specific scope and period.

SCF contains common situational information but does not impose identical beliefs, emotions, memories, or reactions on participants.

## 8.2 Social Context

**Canonical name:** Social Context

**Definition:**

The relevant social and situational conditions influencing an entity's behavior within a particular interaction or environment.

Social Context may be represented through an SCF instance or other explicitly defined contextual structures.

## 8.3 Participant

**Canonical name:** Participant

**Definition:**

An entity included in a defined interaction, group activity, or social context.

Participation does not automatically imply awareness of every associated event or fact.

## 8.4 Relationship

**Canonical name:** Relationship

**Definition:**

A persistent representation of a social connection between two or more entities.

A relationship may contain directionality, history, multiple dimensions, and context-dependent changes.

## 8.5 Autonomous Relationship Dynamics

**Canonical name:** Autonomous Relationship Dynamics

**Abbreviation:** ARD

**Definition:**

The subsystem responsible for evaluating social evidence and maintaining persistent relationship transitions.

## 8.6 Relationship Asymmetry

**Canonical name:** Relationship Asymmetry

**Definition:**

A condition in which two entities maintain different internal representations of their relationship with one another.

For example, A may trust B while B distrusts A.

## 8.7 Social Interaction

**Canonical name:** Social Interaction

**Definition:**

An exchange or observable activity involving entities that may produce informational, relational, behavioral, or world-state consequences.

## 8.8 Reputation

**Canonical name:** Reputation

**Definition:**

A socially distributed assessment of an entity based on available information, observed behavior, and the perspectives of other entities.

Reputation may differ between groups and individual observers.

## 8.9 Rumor

**Canonical name:** Rumor

**Definition:**

Information transmitted through social channels whose accuracy has not necessarily been verified.

A rumor must retain its source and provenance where possible.

## 8.10 Collective Entity

**Canonical name:** Collective Entity

**Definition:**

A persistent group or organization represented as an identifiable entity with its own state, membership, and potentially shared goals.

## 8.11 Social Information Propagation

**Canonical name:** Social Information Propagation

**Definition:**

The process through which information spreads between entities through authorized social channels.

Propagation does not guarantee acceptance or belief.

# 9. World and Event Terms

## 9.1 World State

**Canonical name:** World State

**Definition:**

The authoritative representation of the current objective condition of the simulated environment.

## 9.2 World Event

**Canonical name:** World Event

**Definition:**

A recorded objective occurrence within the simulated environment.

World Events may be associated with state transitions, actors, locations, causes, and consequences.

## 9.3 Event Source

**Canonical name:** Event Source

**Definition:**

The entity, subsystem, or external interface responsible for originating an event or submitting it for validation.

## 9.4 Event Provenance

**Canonical name:** Event Provenance

**Definition:**

The information identifying the origin and causal history of an event.

## 9.5 Event Causality

**Canonical name:** Event Causality

**Definition:**

The relationship between an event and the preceding conditions, actions, or events that contributed to its occurrence.

## 9.6 Event Propagation

**Canonical name:** Event Propagation

**Definition:**

The controlled distribution of event information to relevant subsystems or entities.

Event propagation is not equivalent to universal character awareness.

## 9.7 Command

**Canonical name:** Command

**Definition:**

An explicit request to perform an operation or initiate a state transition.

A command may be accepted, rejected, delayed, or fail.

## 9.8 Event Record

**Canonical name:** Event Record

**Definition:**

A structured representation of an accepted occurrence or other explicitly classified event.

## 9.9 Derived State

**Canonical name:** Derived State

**Definition:**

Information calculated or constructed from authoritative data rather than maintained as an independent source of truth.

## 9.10 Authoritative State

**Canonical name:** Authoritative State

**Definition:**

The accepted state representation owned by a designated subsystem and used as the source of truth for its domain.

# 10. Narrative Terms

## 10.1 Narrative Coordination

**Canonical name:** Narrative Coordination

**Definition:**

The process of coordinating autonomous simulation with authored story structures, narrative constraints, and player-facing experience requirements.

## 10.2 Narrative Constraint

**Canonical name:** Narrative Constraint

**Definition:**

A defined condition limiting or influencing which events, transitions, or actions are permitted within a particular narrative context.

## 10.3 Narrative Relevance

**Canonical name:** Narrative Relevance

**Definition:**

An assessment of how significant an event, entity, or state transition is to the current or intended player experience.

## 10.4 Emergent Narrative

**Canonical name:** Emergent Narrative

**Definition:**

A sequence of meaningful events arising from interactions between simulated entities and world systems without requiring every individual event to be explicitly authored in advance.

## 10.5 Authored Event

**Canonical name:** Authored Event

**Definition:**

An event or event requirement explicitly defined by the game author or narrative design.

Its world-state consequences must still pass the applicable execution and validation procedures.

# 11. Computational Architecture Terms

## 11.1 Computational Orchestration

**Canonical name:** Computational Orchestration

**Definition:**

The coordination of simulation tasks, execution timing, computational priorities, processing depth, and resource allocation.

## 11.2 Simulation Scheduler

**Canonical name:** Simulation Scheduler

**Definition:**

The subsystem responsible for scheduling and coordinating eligible simulation tasks.

## 11.3 Simulation Fidelity

**Canonical name:** Simulation Fidelity

**Definition:**

The level of computational and behavioral detail used to represent or process an entity or world process.

Different fidelity levels may use different processing frequencies, detail levels, and reasoning mechanisms.

## 11.4 Adaptive Computational Depth

**Canonical name:** Adaptive Computational Depth

**Definition:**

The selection of processing complexity according to the relevance, uncertainty, importance, and resource cost of a simulation task.

## 11.5 Active Simulation

**Canonical name:** Active Simulation

**Definition:**

A higher-detail processing mode in which relevant entities or processes receive more frequent and detailed computational updates.

## 11.6 Background Simulation

**Canonical name:** Background Simulation

**Definition:**

A reduced or deferred processing mode used for entities and processes that do not currently require high-detail computation.

## 11.7 Abstract Simulation

**Canonical name:** Abstract Simulation

**Definition:**

A representation in which selected processes are advanced through higher-level state transitions rather than detailed individual operations.

## 11.8 Computational Budget

**Canonical name:** Computational Budget

**Definition:**

A defined allocation of computational resources available to a task, subsystem, or simulation interval.

## 11.9 Reasoning Task

**Canonical name:** Reasoning Task

**Definition:**

A scheduled computational operation intended to produce an interpretation, assessment, plan, or other reasoning result.

## 11.10 Model Independence

**Canonical name:** Model Independence

**Definition:**

The architectural property allowing character identity, persistent state, memory, and world continuity to remain independent of a particular LLM provider or model version.

## 11.11 LLM Adapter

**Canonical name:** LLM Adapter

**Definition:**

An integration component providing a standardized interface to one or more external or local language models.

## 11.12 Inference

**Canonical name:** Inference

**Definition:**

The execution of a model request that produces an output from supplied input and model parameters.

In this document, the term must be distinguished from the broader cognitive term used for drawing conclusions from evidence.

Where ambiguity exists, use **Model Inference** for LLM execution and **Cognitive Inference** for character reasoning.

# 12. Architecture and Engineering Terms

## 12.1 Subsystem

**Canonical name:** Subsystem

**Definition:**

A logical architectural unit responsible for a defined group of related capabilities.

## 12.2 Component

**Canonical name:** Component

**Definition:**

A defined implementation or architectural unit within a subsystem.

A component may contain internal logic and expose explicit interfaces.

## 12.3 Interface

**Canonical name:** Interface

**Definition:**

A documented contract through which components or subsystems exchange requests, responses, commands, or events.

## 12.4 Contract

**Canonical name:** Contract

**Definition:**

A formal specification of permitted interaction, expected data, behavior, constraints, and outcomes between system elements.

## 12.5 Schema

**Canonical name:** Schema

**Definition:**

A formal definition of the structure, types, constraints, and semantics of a data representation.

## 12.6 State Transition

**Canonical name:** State Transition

**Definition:**

A validated change from one defined state to another.

## 12.7 Persistence

**Canonical name:** Persistence

**Definition:**

The capability to retain and recover relevant data across runtime interruptions and sessions.

## 12.8 Snapshot

**Canonical name:** Snapshot

**Definition:**

A point-in-time representation of selected system state intended to support recovery, inspection, or efficient reconstruction.

## 12.9 Idempotency

**Canonical name:** Idempotency

**Definition:**

A property of an operation whereby repeating the same authorized request does not produce unintended additional effects.

## 12.10 Traceability

**Canonical name:** Traceability

**Definition:**

The ability to connect a result, state transition, or architectural decision to its origin, inputs, dependencies, and relevant evidence.

## 12.11 Observability

**Canonical name:** Observability

**Definition:**

The ability to inspect system behavior through logs, traces, metrics, and other diagnostic outputs.

## 12.12 Graceful Degradation

**Canonical name:** Graceful Degradation

**Definition:**

The ability to preserve essential system behavior when optional components or capabilities become unavailable.

# 13. Canonical Acronym Registry

| Acronym | Canonical expansion | Domain |
|---|---|---|
| VITA-NPS11 | Project name | System |
| ADCE | Autonomous Digital Character Engineering | Research |
| SCF | Social Context Field | Social |
| ARD | Autonomous Relationship Dynamics | Social |
| WEL | World Event Ledger | World |
| LLM | Large Language Model | Model Integration |
| API | Application Programming Interface | Integration |
| ADR | Architecture Decision Record | Governance |
| CEM | Character Entity Model | Character |
| BBE | Bounded Behavioral Entropy | Behavior research |
| EDC | Event-Driven Cognition | Cognition |
| NRG | Narrative Relevance Governor | Narrative |
| CPS | Consequence Proportionality System | Behavior |
| AVL | Action Validation Layer | Action |
| GMS | Goal Management System | Motivation |
| ISC | Individual Social Cognition | Social cognition |

**Important:** BBE, EDC, NRG, CPS, AVL, GMS, and ISC are terms inherited from the project's earlier conceptual architecture work. Their final scope and implementation status must be established in the relevant specifications. Their inclusion in this glossary does not mean they are already implemented or formally approved components.

# 14. Terminology Distinction Registry

The following distinctions are mandatory because these concepts are easily confused.

| Concept A | Concept B | Required distinction |
|---|---|---|
| Identity | State | Persistent identity versus current condition |
| Observation | Interpretation | Accessible information versus its meaning |
| Interpretation | Belief | Situational assessment versus accepted proposition |
| Memory | Knowledge | Retained experience versus current informational state |
| Knowledge | World Truth | Character information versus objective world state |
| Memory | World Event | Individual experience record versus objective occurrence |
| Motivation | Goal | Reason for pursuing something versus desired outcome |
| Goal | Decision | Intended result versus selected course of action |
| Decision | Action | Selected proposal versus attempted execution |
| Action Proposal | World Event | Intention versus accepted occurrence |
| Social Context | Individual Cognition | Shared situation versus personal interpretation |
| Relationship | Reputation | Interpersonal connection versus socially distributed assessment |
| Rumor | Verified Information | Unconfirmed transmission versus supported information |
| Group | Individual Character | Collective entity versus individual entity |
| Narrative Relevance | World Validity | Story importance versus objective validity |
| Simulation Fidelity | Character Existence | Processing detail versus persistent existence |
| Model Inference | Authoritative State | Generated output versus accepted system state |
| Derived State | Authoritative State | Calculated representation versus source of truth |

# 15. Canonical Naming Conventions

The following naming rules apply to future technical documentation.

## 15.1 Subsystems

Use descriptive PascalCase names.

Examples:

- `CharacterIdentitySystem`
- `MemorySystem`
- `RelationshipDynamics`
- `WorldEventSystem`
- `ComputationalOrchestration`

## 15.2 Interfaces

Use descriptive names ending with `Interface` where appropriate.

Examples:

- `CharacterIdentityInterface`
- `WorldStateInterface`
- `MemoryRetrievalInterface`
- `ActionExecutionInterface`

Final interface identifiers must also receive stable `VITA-IF-NNN` registry entries.

## 15.3 Schemas

Use descriptive names ending with `Schema`.

Examples:

- `CharacterIdentitySchema`
- `WorldEventSchema`
- `RelationshipSchema`
- `SocialContextSchema`

Final schema identifiers must receive stable `VITA-SCHEMA-NNN` registry entries.

## 15.4 Events

Event names should describe an occurrence using a consistent past-tense or completed-state convention where appropriate.

Examples:

- `CharacterCreated`
- `MemoryCreated`
- `RelationshipChanged`
- `WorldEventRecorded`
- `ActionCompleted`
- `GoalAbandoned`

## 15.5 Commands

Command names should describe the requested operation.

Examples:

- `CreateCharacter`
- `RetrieveMemory`
- `ProposeAction`
- `UpdateRelationship`
- `AdvanceSimulation`

A command name must not imply that the operation has already succeeded.

# 16. Deprecated and Ambiguous Terminology

The following expressions should not be used without qualification.

| Ambiguous expression | Preferred expression |
|---|---|
| NPC brain | Individual Cognition System |
| Global memory | World Event Ledger or explicitly named shared store |
| Character personality | Character Identity and State, with exact domain specified |
| AI decision | Decision Engine output or Model Inference result |
| Character knows | Character has an established knowledge record |
| Everyone knows | Information is socially distributed; individual access remains separate |
| NPC thinks | A defined cognitive processing operation occurs |
| NPC is alive | Character exists in the simulation and has a defined lifecycle state |
| AI consciousness | Not an architectural claim of VITA-NPS11 |
| Random behavior | Bounded behavioral variation or another precise mechanism |
| NPC simulation | Specify character, social, world, or computational simulation |

The purpose of this section is not to prohibit natural language.

It is to prevent ambiguous terms from entering technical specifications.

# 17. New Term Admission Procedure

A new canonical term may be introduced when:

1. It represents a distinct concept.
2. It has a clearly defined scope.
3. It is not already covered by an existing term.
4. It has a stable name.
5. Its relationship to existing concepts is documented.
6. It is relevant to architecture, implementation, or research.

The addition must be reflected in this document.

If the term introduces a new subsystem, interface, schema, or architectural principle, the corresponding registries must also be updated.

# 18. Terminology Acceptance Conditions

This document may be considered structurally approved when:

1. Core architectural concepts have unambiguous definitions.
2. Critical concept pairs have explicit distinctions.
3. Canonical names are consistent with VITA-DOC-003 and VITA-DOC-004.
4. Abbreviations are unique and documented.
5. Implementation names can be derived consistently.
6. New terms can be added through a controlled process.
7. No definition contradicts the approved architectural principles.

# 19. Document Maintenance

This glossary is a living technical document.

It must be updated when:

- A new architectural concept is introduced.
- A subsystem receives an approved name change.
- An existing term is redefined.
- A new interface or schema family is established.
- Ambiguous terminology causes architectural inconsistency.
- Research results require a more precise conceptual distinction.

The glossary must not be expanded with speculative names that have no defined purpose.

---

# Final Statement

VITA-NPS11 requires a shared technical language.

The distinction between identity and state, perception and interpretation, memory and world history, motivation and goals, decisions and actions, shared context and individual cognition must remain consistent throughout the project.

Terminology is not merely documentation style.

It defines how the system is understood, decomposed, implemented, tested, and extended.

**If two documents use the same word for different mechanisms, the architecture is already beginning to diverge.**

---

**Document ID:** VITA-DOC-005  
**Version:** 0.1.0  
**Status:** DRAFT  
**Parent documents:** VITA-DOC-000, VITA-DOC-001, VITA-DOC-002, VITA-DOC-003, VITA-DOC-004  
**Next document:** VITA-DOC-006 — ARCHITECTURE DECISION GOVERNANCE
