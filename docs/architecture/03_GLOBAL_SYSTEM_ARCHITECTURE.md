# VITA-NPS11 — GLOBAL SYSTEM ARCHITECTURE

**Project:** VITA-NPS11  
**Document ID:** VITA-DOC-003  
**Document version:** 0.1.0  
**Status:** DRAFT  
**Author:** Хальвита Евгений Александрович (HALVITA)  
**Document type:** Global System Architecture Specification  
**Parent documents:**
- VITA-DOC-000 — Architecture Master Index
- VITA-DOC-001 — System Vision and Scope
- VITA-DOC-002 — Architectural Principles

---

# 1. Document Purpose

This document defines the global architecture of VITA-NPS11.

It establishes the major architectural subsystems, their responsibilities, relationships, information flows, state ownership, execution boundaries, and integration points.

Its purpose is to provide one coherent structural model for the entire project.

The architecture must connect the following concerns:

- Persistent digital character identity.
- Individual cognition and perception.
- Memory and accumulated experience.
- Knowledge and belief formation.
- Motivation and goal management.
- Autonomous decision-making.
- Action execution.
- Social interaction.
- Relationship development.
- World-state evolution.
- Event processing.
- Narrative coordination.
- Computational orchestration.
- External model integration.
- Game-engine integration.
- Research and evaluation.

The system must be understood as an interconnected architecture rather than a collection of independent NPC features.

This document defines architectural responsibilities and conceptual execution flows.

It does not yet prescribe the complete implementation of every subsystem, specific algorithms, programming language, storage engine, or deployment technology.

# 2. Global Architectural Model

VITA-NPS11 is designed as a modular, event-oriented, stateful simulation architecture.

Its primary purpose is to coordinate persistent entities operating within a persistent world.

The architecture consists of interconnected subsystems organized into several functional layers.

At the highest level, the system can be represented as:

1. External Environment and Integration.
2. World State and Event Infrastructure.
3. Perception and Information Distribution.
4. Character Identity and Cognition.
5. Memory, Knowledge and Experience.
6. Motivation and Decision-Making.
7. Action and Interaction.
8. Social and Collective Simulation.
9. Narrative Coordination.
10. Computational Orchestration.
11. Persistence, Observability and Evaluation.

These layers describe architectural responsibilities, not a requirement for eleven separate runtime processes.

A deployment may combine multiple modules into one process or distribute them across several services.

The logical boundaries must remain explicit regardless of deployment topology.

# 3. Global Architecture Diagram

The following diagram illustrates the principal relationships between the external game environment, world simulation, individual character processing, social dynamics, and computational orchestration.

```mermaid
flowchart TB
    GAME["GAME ENVIRONMENT"]
    API["ENGINE ADAPTERS AND EXTERNAL INTERFACES"]

    subgraph WORLD["WORLD AND EVENT INFRASTRUCTURE"]
        WS["WORLD STATE"]
        EV["WORLD EVENT SYSTEM"]
        WEL["WORLD EVENT LEDGER"]
        CTX["SHARED CONTEXT"]
    end

    subgraph CHARACTER["INDIVIDUAL CHARACTER SYSTEM"]
        ID["IDENTITY CORE"]
        PER["PERCEPTION"]
        COG["COGNITION AND INTERPRETATION"]
        MEM["MEMORY AND KNOWLEDGE"]
        MOT["MOTIVATION AND GOALS"]
        DEC["DECISION ENGINE"]
        ACT["ACTION ENGINE"]
    end

    subgraph SOCIAL["SOCIAL SIMULATION"]
        REL["RELATIONSHIP DYNAMICS"]
        REP["REPUTATION AND INFORMATION"]
        GRP["GROUPS AND ORGANIZATIONS"]
    end

    subgraph NARRATIVE["NARRATIVE COORDINATION"]
        NRG["NARRATIVE CONSTRAINTS"]
        NC["NARRATIVE COORDINATION"]
    end

    subgraph COMPUTE["COMPUTATIONAL ORCHESTRATION"]
        SCH["SIMULATION SCHEDULER"]
        DEPTH["ADAPTIVE COMPUTATIONAL DEPTH"]
        ROUTE["MODEL AND TASK ROUTING"]
    end

    subgraph INFRA["PERSISTENCE AND OBSERVABILITY"]
        DB["PERSISTENT STORAGE"]
        OBS["EVENTS, TRACES AND METRICS"]
    end

    GAME <--> API
    API <--> WS
    API <--> EV

    WS --> EV
    EV --> WEL
    EV --> CTX

    EV --> PER
    CTX --> PER
    ID --> COG
    PER --> COG
    MEM <--> COG
    COG --> MOT
    MOT --> DEC
    DEC --> ACT

    COG <--> REL
    COG <--> REP
    REL <--> GRP
    REP <--> GRP
    CTX <--> SOCIAL

    DEC <--> NC
    NRG --> NC
    NC --> ACT

    ACT --> EV
    ACT --> API

    SCH --> PER
    SCH --> COG
    SCH --> MOT
    SCH --> DEC
    DEPTH --> SCH
    ROUTE --> COG

    WEL --> DB
    WS --> DB
    ID --> DB
    MEM --> DB
    REL --> DB
    GRP --> DB

    EV --> OBS
    DEC --> OBS
    ACT --> OBS
    SCH --> OBS
```

This diagram represents logical relationships.

It does not define every message, transaction, execution order, or internal API. Those must be specified in the relevant component and interface documents.

# 4. Architectural Planes

For architectural clarity, VITA-NPS11 is divided into six major planes.

Each plane groups related responsibilities while preserving connections with the rest of the system.

## 4.1 World Plane

**Purpose:** Maintain the authoritative simulated environment.

Responsibilities:

- World-state representation.
- Entity and object state.
- Environmental conditions.
- Locations and spatial context.
- World event processing.
- Event history.
- Resource and ownership changes.
- World-state validation.

Primary domains:

- World State Architecture.
- World Event System.
- World Event Ledger.
- Environment and Object Interaction.

The World Plane determines what has actually happened in the simulated environment.

It does not determine what every character knows about those events.

## 4.2 Character Plane

**Purpose:** Maintain persistent individual characters and their internal computational states.

Responsibilities:

- Character identity.
- Character lifecycle.
- Individual state.
- Perception.
- Cognition.
- Memory.
- Knowledge.
- Beliefs.
- Motivations.
- Goals.
- Decisions.
- Actions.

Each persistent character must have an independently addressable identity and state.

The Character Plane is responsible for individual continuity.

## 4.3 Social Plane

**Purpose:** Simulate interactions between characters and collective entities.

Responsibilities:

- Relationship dynamics.
- Social contexts.
- Group membership.
- Reputation.
- Rumors.
- Information propagation.
- Cooperation.
- Conflict.
- Organizational behavior.
- Collective state.

The Social Plane must connect individual character behavior with group-level processes without erasing individual differences.

## 4.4 Narrative Plane

**Purpose:** Coordinate autonomous simulation with authored game structure.

Responsibilities:

- Narrative constraints.
- Event relevance.
- Story-state awareness.
- Critical event protection.
- Emergent event coordination.
- Narrative continuity.
- Player-facing presentation requirements.

The Narrative Plane does not own objective world truth.

It coordinates constraints and priorities that influence which actions and events are permitted, relevant, or desirable within the designed experience.

## 4.5 Computation Plane

**Purpose:** Allocate computational resources and coordinate simulation execution.

Responsibilities:

- Scheduling.
- Processing priorities.
- Simulation frequency.
- Adaptive reasoning depth.
- Task routing.
- LLM invocation.
- Background processing.
- Load management.
- Simulation fidelity transitions.

The Computation Plane determines how and when work is performed.

It must not silently change the semantic meaning of authoritative state.

## 4.6 Infrastructure Plane

**Purpose:** Provide shared technical capabilities required by all other planes.

Responsibilities:

- Persistent storage.
- Data serialization.
- Schema versioning.
- Event transport.
- Interface management.
- Observability.
- Logging.
- Metrics.
- Error handling.
- Recovery.
- Configuration.

The Infrastructure Plane supports the architecture but must not absorb the business logic of individual simulation domains.

# 5. Major Architectural Subsystems

The following subsystem registry defines the primary logical modules.

These are architectural names, not final implementation package names.

Formal component identifiers will be assigned through the component registry and subsequent specifications.

## 5.1 Character Identity Subsystem

**Canonical name:** Character Identity System

Responsibilities:

- Stable character identification.
- Persistent identity attributes.
- Identity continuity.
- Character initialization.
- Identity adaptation boundaries.
- Identity integrity.

Owns:

- Canonical character identity.
- Identity version.
- Stable identity references.
- Identity-specific persistent attributes.

Does not own:

- Full memory contents.
- World event history.
- Relationship state.
- Action execution.

## 5.2 Character State Subsystem

**Canonical name:** Character State System

Responsibilities:

- Current internal character state.
- Temporary and persistent state attributes.
- State transitions.
- State validation.
- State snapshots.

It provides a consistent representation of the character's current computational condition.

It must distinguish persistent attributes from transient conditions.

## 5.3 Perception Subsystem

**Canonical name:** Perception System

Responsibilities:

- Environmental perception.
- Social perception.
- Event visibility.
- Auditory and visual information interfaces.
- Information filtering.
- Perceptual limitations.
- Observation records.

It determines what information is accessible to a character.

It does not decide that every accessible piece of information is understood or believed.

## 5.4 Cognition Subsystem

**Canonical name:** Individual Cognition System

Responsibilities:

- Context interpretation.
- Information integration.
- Inference.
- Belief evaluation.
- Cognitive state updates.
- Situation assessment.
- Uncertainty handling.

It operates on information available to the individual character.

Its output may influence memory, goals, decisions, and social interpretation.

## 5.5 Memory Subsystem

**Canonical name:** Character Memory System

Responsibilities:

- Experience encoding.
- Memory storage.
- Memory retrieval.
- Memory consolidation.
- Memory prioritization.
- Memory decay or compression where appropriate.
- Experience-based state updates.

Memory must remain separate from objective world event history.

The Memory System stores character-accessible experiences and information, not an unrestricted copy of the entire world.

## 5.6 Knowledge and Belief Subsystem

**Canonical name:** Knowledge and Belief System

Responsibilities:

- Knowledge representation.
- Belief formation.
- Belief confidence.
- Evidence association.
- Contradiction handling.
- Belief revision.
- Information provenance.

This subsystem represents what a character considers true or plausible.

Its state must not be confused with authoritative world state.

## 5.7 Motivation Subsystem

**Canonical name:** Motivation System

Responsibilities:

- Needs.
- Drives.
- Desires.
- Preferences.
- Internal priorities.
- Motivational conflict.
- Motivation adaptation.

It provides inputs for goal formation and prioritization.

## 5.8 Goal Management Subsystem

**Canonical name:** Goal Management System

Responsibilities:

- Goal creation.
- Goal prioritization.
- Goal dependencies.
- Goal progress.
- Goal completion.
- Goal interruption.
- Goal abandonment.
- Goal reassessment.

Goals must have explicit ownership, lifecycle, and status.

## 5.9 Decision Subsystem

**Canonical name:** Decision Engine

Responsibilities:

- Situation evaluation.
- Candidate action generation.
- Goal alignment.
- Risk evaluation.
- Action selection.
- Decision trace generation.
- Reassessment.

It produces action proposals, not automatically executed world changes.

## 5.10 Action Subsystem

**Canonical name:** Action Engine

Responsibilities:

- Action validation.
- Capability checking.
- Action execution requests.
- Action lifecycle.
- Result processing.
- Failure handling.
- Action consequence reporting.

The Action Engine must interact with authoritative world interfaces rather than directly modifying arbitrary world state.

## 5.11 Social Context Subsystem

**Canonical name:** Social Context Field (SCF)

Responsibilities:

- Representation of shared social situations.
- Participant identification.
- Context scope.
- Context lifetime.
- Group-level situational factors.
- Context change propagation.

SCF represents common situational information.

It does not represent a shared mind or universal group belief.

## 5.12 Relationship Subsystem

**Canonical name:** Autonomous Relationship Dynamics (ARD)

Responsibilities:

- Individual relationship state.
- Relationship history.
- Trust and distrust.
- Cooperation.
- Hostility.
- Personal affinity.
- Relationship transitions.
- Relationship asymmetry.

Relationships must be represented between identifiable entities.

The system must allow A's relationship toward B to differ from B's relationship toward A.

## 5.13 Social Information Subsystem

**Canonical name:** Social Information and Reputation System

Responsibilities:

- Rumor propagation.
- Reputation.
- Information transmission.
- Source credibility.
- Social influence.
- Public knowledge.
- Organizational information channels.

Information distribution must respect access, distance, communication, and provenance rules.

## 5.14 Group and Organization Subsystem

**Canonical name:** Collective Entity System

Responsibilities:

- Group identity.
- Membership.
- Group goals.
- Group relationships.
- Organizational roles.
- Collective state.
- Membership changes.
- Group-level decisions.

It must preserve the distinction between individual characters and collective entities.

## 5.15 World Event Subsystem

**Canonical name:** World Event System

Responsibilities:

- Event creation.
- Event validation.
- Event ordering.
- Event processing.
- Event propagation.
- Event consequences.
- Event history references.

It provides the primary event infrastructure connecting the world and character systems.

## 5.16 World State Subsystem

**Canonical name:** World State System

Responsibilities:

- Authoritative environment state.
- Object state.
- Entity state.
- Location state.
- Resource state.
- Ownership.
- Environmental changes.
- World-state validation.

It owns authoritative simulated world conditions.

## 5.17 Narrative Coordination Subsystem

**Canonical name:** Narrative Coordination System

Responsibilities:

- Narrative constraints.
- Story-state conditions.
- Critical event requirements.
- Event relevance.
- Authored and emergent event coordination.
- Narrative continuity.

It must not silently overwrite objective event history or individual memories.

## 5.18 Computational Orchestration Subsystem

**Canonical name:** Computational Orchestration System

Responsibilities:

- Task scheduling.
- Simulation priorities.
- Reasoning-depth selection.
- Workload management.
- Background execution.
- LLM routing.
- Simulation fidelity control.

It coordinates the execution of other subsystems.

## 5.19 Persistence Subsystem

**Canonical name:** Persistence and Storage System

Responsibilities:

- Durable storage.
- Serialization.
- State snapshots.
- Event persistence.
- Schema migrations.
- Recovery.
- Transaction management.

Persistent data must be recoverable according to the guarantees defined by each subsystem.

## 5.20 Observability Subsystem

**Canonical name:** Observability and Diagnostics System

Responsibilities:

- Structured logs.
- Decision traces.
- Event traces.
- State transition records.
- Performance measurements.
- Error diagnostics.
- Simulation inspection.
- Research data export.

It makes system behavior inspectable without becoming the owner of the underlying simulation state.

# 6. State Ownership Architecture

A critical requirement of VITA-NPS11 is that every authoritative category of state must have a defined owner.

Without ownership, independent modules may overwrite one another or produce contradictory representations.

The initial ownership model is:

| State category | Authoritative owner |
|---|---|
| Character identity | Character Identity System |
| Current character state | Character State System |
| Perceptual observations | Perception System |
| Individual memories | Character Memory System |
| Knowledge and beliefs | Knowledge and Belief System |
| Motivations | Motivation System |
| Goals | Goal Management System |
| Action lifecycle | Action Engine |
| Objective world state | World State System |
| Objective event history | World Event System / World Event Ledger |
| Relationships | Relationship Subsystem |
| Shared social contexts | Social Context Subsystem |
| Group state | Collective Entity System |
| Narrative constraints | Narrative Coordination System |
| Scheduling state | Computational Orchestration System |
| Persistent storage representation | Persistence Subsystem |

An owner may accept commands from other modules.

However, other modules must not directly overwrite its authoritative state outside the documented interface.

For example:

The Decision Engine may propose an action.

The Action Engine validates and submits it.

The World State System determines whether the resulting environmental change is valid.

The World Event System records the accepted occurrence.

The Memory System may later receive information about the event through the perception and information-distribution mechanisms.

This separation prevents proposed intentions, accepted actions, and actual world events from becoming indistinguishable.

# 7. Event-Centric Architecture

Events are a fundamental coordination mechanism within VITA-NPS11.

They connect world changes, character perception, memory formation, social processes, and subsequent decisions.

The architecture must distinguish several event categories.

## 7.1 World Events

Represent objective occurrences in the simulated environment.

Examples:

- A door is destroyed.
- A character dies.
- An object changes ownership.
- A battle begins.
- A building catches fire.
- A political decision is enacted.

## 7.2 Character Events

Represent events concerning an individual character.

Examples:

- A character makes a decision.
- A character receives information.
- A character changes a goal.
- A character experiences a state transition.

A character event is not automatically an objective world event.

## 7.3 Social Events

Represent interactions and changes involving multiple social entities.

Examples:

- Two characters form an agreement.
- A group expels a member.
- A rumor spreads.
- An alliance is established.
- A public accusation occurs.

## 7.4 Narrative Events

Represent authored or coordinated story-level occurrences.

Examples:

- A protected story event becomes available.
- A critical character enters a narrative sequence.
- A world condition enables a quest.
- An emergent event becomes narratively relevant.

Narrative events must not automatically be treated as objective world changes until their corresponding world-state effects have been validated.

# 8. Global Event Processing Pipeline

The general event processing pipeline is:

```mermaid
flowchart TD
    A["Event or Action Proposal"]
    B["Validation"]
    C{"Authorized and valid?"}
    D["Reject or defer"]
    E["Commit authoritative state change"]
    F["Record objective event"]
    G["Determine affected entities"]
    H["Evaluate access and visibility"]
    I["Deliver information"]
    J["Individual perception"]
    K["Individual interpretation"]
    L["Memory and knowledge update"]
    M["Motivation and goal reassessment"]
    N["Future decisions"]

    A --> B
    B --> C
    C -->|No| D
    C -->|Yes| E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
    M --> N
```

This pipeline describes the logical processing path.

It does not require every event to trigger every subsystem.

An irrelevant event may require no character-level processing.

A routine event may use inexpensive deterministic processing.

A significant social event may require deeper individual interpretation.

The Computational Orchestration System determines the appropriate execution strategy.

# 9. Command and Event Separation

VITA-NPS11 must distinguish commands from events.

A command expresses an intention or request to perform an operation.

An event records an occurrence that has been accepted or observed according to the relevant system contract.

Examples:

| Command | Resulting event |
|---|---|
| Move to location | Character arrived at location |
| Attack target | Attack was executed |
| Purchase item | Ownership changed |
| Speak to character | Dialogue interaction occurred |
| Join organization | Membership was established |
| Open door | Door state changed |

A command may fail.

A command may be rejected.

A command may be delayed.

A command may produce several events.

An event must not be created merely because a command was proposed.

This distinction is essential for preventing hallucinated actions and false world-state changes.

# 10. Individual Character Processing Cycle

Each persistent character operates through an individual processing cycle.

The conceptual cycle is:

1. Receive relevant information.
2. Evaluate perceptual conditions.
3. Interpret the current situation.
4. Retrieve relevant memory and knowledge.
5. Update internal state where necessary.
6. Evaluate motivations and goals.
7. Generate possible decisions.
8. Evaluate candidate actions.
9. Validate action constraints.
10. Submit an authorized action.
11. Receive execution results.
12. Record relevant experience.
13. Continue or revise active goals.

The cycle is not necessarily executed as one uninterrupted process.

Some operations may be event-driven.

Others may run periodically.

Some may be deferred until a character becomes computationally relevant.

The character must preserve continuity between processing cycles.

# 11. Social Simulation Architecture

Social simulation is not an optional extension to individual NPC behavior.

It is a major architectural domain.

The Social Plane must coordinate three distinct levels.

## 11.1 Individual Social State

Contains the character's own:

- Relationships.
- Social experiences.
- Beliefs about other characters.
- Reputation assessments.
- Group memberships.
- Social goals.
- Personal obligations.

## 11.2 Shared Social Context

Represents the situation affecting multiple participants.

Examples:

A tavern contains soldiers returning from battle.

The shared context may include:

- Recent military victory.
- Alcohol consumption.
- High emotional intensity.
- Public celebration.
- Existing rivalries.
- Available resources.
- Presence of outsiders.

Different characters interpret this context according to their own experiences and motivations.

One soldier celebrates.

Another remembers a fallen companion.

A third becomes aggressive toward an opposing faction.

A fourth attempts to prevent a fight.

The context is shared, but the reactions are individual.

## 11.3 Collective State

Represents the properties of groups and organizations.

Examples:

- Membership.
- Leadership.
- Shared objectives.
- Collective resources.
- Organizational reputation.
- Internal divisions.
- External alliances.

Collective state may influence individual characters, but it must not automatically replace their personal decisions.

# 12. Narrative Integration Architecture

The Narrative Plane coordinates the relationship between authored structure and emergent simulation.

It must provide mechanisms for:

- Narrative constraints.
- Critical event protection.
- Story-state awareness.
- Event relevance assessment.
- Character and location relevance.
- Emergent event coordination.
- Narrative continuity.

The architecture must distinguish between:

**World validity:** whether a state transition is allowed by the simulated world's rules.

**Narrative compatibility:** whether an otherwise valid transition conflicts with protected narrative requirements.

**Presentation priority:** whether an event should be surfaced to the player.

These are different concerns.

An event may be valid but narratively unimportant.

An event may be important but not immediately presented.

An authored narrative event may establish a constraint without directly modifying objective world state.

The exact arbitration mechanism will be defined in the Narrative Coordination specifications.

# 13. Computational Orchestration Architecture

The Computational Plane coordinates work across all other planes.

Its responsibility is not to make every character think continuously.

Instead, it determines which processing tasks must be executed, when they must be executed, and at what level of computational depth.

The architecture must support:

- Event-driven activation.
- Periodic processing.
- Scheduled activities.
- Priority-based execution.
- Background simulation.
- Deferred reasoning.
- LLM task routing.
- Resource budgeting.
- Simulation fidelity transitions.

A character may be:

- Actively processing a significant event.
- Waiting for relevant information.
- Executing a routine.
- Participating in background simulation.
- Temporarily represented through an aggregated state.

These are computational execution conditions, not changes in the character's identity.

A reduction in processing frequency must not imply that the character ceases to exist in the world.

# 14. LLM Integration Boundary

LLMs are optional cognitive and expressive resources within VITA-NPS11.

They may assist with:

- Dialogue generation.
- Contextual interpretation.
- Complex reasoning.
- Planning proposals.
- Information summarization.
- Social interaction analysis.
- Narrative expression.

However, an LLM must not become the authoritative owner of:

- Character identity.
- Persistent memory.
- Objective world state.
- Event history.
- Relationship state.
- Action execution.
- Resource ownership.
- Game-engine state.

The system must define explicit request and response contracts for model interactions.

A model may propose an action, but the relevant subsystem must validate it.

A model may produce an interpretation, but the character's belief system determines how that interpretation is stored.

A model may generate dialogue, but dialogue alone must not automatically create objective world events.

The architecture must remain functional for core deterministic operations when an LLM is unavailable.

# 15. Persistence Architecture

Persistent state must be stored according to explicit ownership and schema rules.

The Persistence Plane must support separate logical data domains.

At minimum:

- Character identity records.
- Character state records.
- Character memory records.
- Knowledge and belief records.
- Motivation and goal records.
- Relationship records.
- Group and organization records.
- World-state records.
- Event history.
- Narrative state.
- Simulation scheduler state.
- Schema and migration metadata.

The architecture must distinguish authoritative records from derived or cached representations.

Examples:

A character's belief about another character is not the same as the authoritative relationship history.

A cached social context is not the same as the underlying world event history.

A generated summary is not a replacement for the authoritative memory records from which it was derived.

Persistence guarantees, transaction boundaries, and data schemas will be specified separately.

# 16. External Integration Architecture

VITA-NPS11 must communicate with external environments through explicit adapters.

## 16.1 Game Engine Adapter

Responsible for translating between VITA-NPS11 simulation contracts and the game engine's interfaces.

Expected responsibilities:

- Receive world information.
- Synchronize relevant entities.
- Submit action requests.
- Receive execution results.
- Exchange events.
- Coordinate simulation time.
- Expose environment capabilities.

The game engine remains responsible for its own rendering, animation, physics, input, and other native systems.

## 16.2 LLM Adapter

Responsible for communication with external or local generative models.

Expected responsibilities:

- Model selection.
- Request serialization.
- Response parsing.
- Timeout handling.
- Error handling.
- Capability declaration.
- Version tracking.
- Provider-specific compatibility.

## 16.3 External Service Adapter

Provides optional connections to other services where required.

Examples may include:

- Voice generation.
- Speech recognition.
- External knowledge sources.
- Analytics.
- Cloud storage.
- Distributed simulation services.

These adapters must not introduce uncontrolled dependencies into the core character and world architecture.

# 17. Execution Models

VITA-NPS11 must support multiple execution patterns.

## 17.1 Synchronous Processing

Used when an operation must return a result before the next dependent operation can continue.

Examples:

- Validating an action.
- Checking a critical world-state constraint.
- Reading an authoritative character identifier.
- Confirming a committed transaction.

## 17.2 Asynchronous Processing

Used when operations can be scheduled independently.

Examples:

- Background memory consolidation.
- Non-urgent social information propagation.
- Deferred reasoning.
- Long-running model inference.
- Analytics and diagnostics.

## 17.3 Event-Driven Processing

Used when a state change or event activates relevant subsystems.

Examples:

- A character receives a threat.
- A public announcement occurs.
- A group loses its leader.
- A character witnesses a betrayal.

## 17.4 Scheduled Processing

Used for recurring or time-dependent simulation.

Examples:

- Daily routines.
- Resource regeneration.
- Scheduled meetings.
- Periodic group updates.
- Background economic processes.

The architecture must define how these execution models interact.

In particular, asynchronous execution must not bypass state ownership or create uncontrolled concurrent modifications.

# 18. Global Dependency Model

The initial dependency model is:

| Subsystem | Primary dependencies |
|---|---|
| Character Identity | Persistence, identity schema |
| Character State | Identity, persistence |
| Perception | World interfaces, event infrastructure |
| Cognition | Perception, identity, memory, knowledge |
| Memory | Event information, provenance, persistence |
| Knowledge and Beliefs | Perception, cognition, provenance |
| Motivation | Character state, identity, experience |
| Goal Management | Motivation, world state, character state |
| Decision Engine | Goals, cognition, capabilities, constraints |
| Action Engine | Decision output, capabilities, world interfaces |
| Social Context | World events, participants, social state |
| Relationships | Interactions, memory, social context |
| Social Information | Events, communication, provenance |
| Collective Entities | Character identities, relationships, world state |
| World Event System | Validated world operations |
| World State | World entities, event application rules |
| Narrative Coordination | World events, goals, narrative constraints |
| Computational Orchestration | Task interfaces, resource metrics, scheduling |
| Persistence | Canonical schemas and storage contracts |
| Observability | Events, traces, metrics and subsystem interfaces |

This is a logical dependency map.

It does not imply that all listed dependencies require direct runtime calls.

Communication may occur through interfaces, event subscriptions, messages, or shared infrastructure.

The final dependency graph must be refined during component and interface specification.

# 19. Global Information Flow

The architecture must distinguish several information flows.

## 19.1 World-to-Character Flow

World events and environmental conditions provide information that may become available to characters through perception and information distribution.

The world does not directly write every event into every character's memory.

## 19.2 Character-to-World Flow

Characters submit action requests.

The action and world systems validate them.

Accepted actions produce authoritative world changes and corresponding events.

## 19.3 Character-to-Character Flow

Characters may exchange information through communication, observation, social interaction, or other explicitly defined channels.

Information transmission must retain source and provenance where relevant.

## 19.4 Character-to-Social-System Flow

Individual actions and interactions may influence:

- Relationships.
- Reputation.
- Group state.
- Social context.
- Information propagation.

The social system must determine which changes affect other entities.

## 19.5 Social-System-to-Character Flow

Social conditions may influence individual perception, motivations, beliefs, goals, and decisions.

They must not directly force identical character responses.

## 19.6 Narrative-to-Simulation Flow

Narrative constraints and priorities may influence scheduling, candidate selection, or permitted actions.

They must not silently rewrite authoritative history.

## 19.7 Computation-to-System Flow

Computational orchestration controls execution timing, priority, and reasoning depth.

It must not assume ownership of the semantic state being processed.

# 20. Authoritative State and Derived State

The architecture must distinguish between authoritative and derived information.

**Authoritative state** is owned by a designated subsystem and determines the accepted state of the simulation.

**Derived state** is calculated from authoritative records or other explicitly defined inputs.

Examples:

| Information | Classification |
|---|---|
| Character stable identifier | Authoritative |
| Current world ownership | Authoritative |
| Recorded objective event | Authoritative |
| Individual belief | Authoritative within the character's belief domain |
| Relationship state | Authoritative within the relationship domain |
| Cached social context | Derived or versioned |
| Search index of memories | Derived |
| Narrative relevance score | Derived |
| Presentation summary | Derived |
| LLM-generated action proposal | Non-authoritative |
| Predicted future event | Non-authoritative |

Derived state may be cached or recalculated.

It must not silently replace its authoritative source.

When a derived representation becomes stale, the architecture must define whether it is recalculated, invalidated, or temporarily unavailable.

# 21. Temporal Architecture

VITA-NPS11 must support a consistent concept of simulation time.

Different subsystems may process at different frequencies, but their operations must reference a defined temporal model.

The architecture must eventually specify:

- World simulation time.
- Character-local processing time.
- Event timestamps.
- Event ordering.
- Delayed execution.
- Time advancement.
- Paused simulation.
- Time compression.
- Background simulation intervals.
- Concurrent event handling.

A character may not process every intermediate moment.

However, when simulation time advances, the system must preserve the consequences required by the chosen simulation fidelity.

The exact temporal consistency model is deferred to the World Event System and Computational Orchestration specifications.

# 22. Concurrency and Consistency

Multiple subsystems may process related information simultaneously.

For example:

- A character may receive a threat.
- A group may change its position.
- A narrative constraint may become active.
- A world event may modify the character's environment.

The architecture must define how conflicting or overlapping state changes are handled.

The following requirements apply:

1. Authoritative state modifications must have explicit ownership.
2. Concurrent operations must not silently overwrite one another.
3. Event ordering must be defined where causal order matters.
4. Duplicate processing must be controlled.
5. Failed operations must not be reported as committed.
6. Long-running model requests must not hold critical state locks indefinitely.
7. Stale decisions must be revalidated before execution where required.

Specific transaction and concurrency mechanisms will be defined in the relevant technical specifications.

# 23. Failure Isolation and Recovery

The architecture must prevent failures in optional or replaceable modules from unnecessarily destroying unrelated system state.

Examples:

| Failure | Expected architectural response |
|---|---|
| LLM unavailable | Continue deterministic processing where possible |
| Dialogue generation fails | Preserve world and character state |
| Memory retrieval fails | Report degraded cognition and preserve stored records |
| Social update delayed | Retain pending processing according to event guarantees |
| Game engine disconnects | Preserve recoverable simulation state |
| Storage operation fails | Do not report the state change as durably committed |
| Scheduler overload | Apply documented prioritization and backpressure |
| Invalid action proposal | Reject or defer before authoritative execution |

Recovery must be defined by the affected subsystem.

A generic retry mechanism must not be assumed to solve every failure.

# 24. Observability Architecture

All important operations must be inspectable through structured diagnostic mechanisms.

The architecture should provide:

- Character processing traces.
- Event lifecycle traces.
- Decision records.
- Action execution records.
- Memory update records.
- Relationship transition records.
- Social context changes.
- Scheduler activity.
- Model request metadata.
- State persistence results.
- Error and recovery records.

Observability must make it possible to reconstruct why an important action occurred.

For example, developers should be able to inspect:

- Which event influenced a character.
- What information was accessible.
- Which memories were retrieved.
- What goals were active.
- Which candidate actions were considered.
- Why an action was selected.
- Whether it was validated.
- What world changes resulted.

This is essential for debugging, research, and behavioral evaluation.

# 25. Architectural Extension Points

The architecture must permit future subsystems without requiring a redesign of the entire platform.

Potential extension areas include:

- Emotional state modeling.
- Spatial cognition.
- Embodied interaction.
- Advanced economic simulation.
- Political systems.
- Cultural transmission.
- Language development.
- Multi-agent planning.
- Procedural world generation.
- Advanced perception models.
- Voice and expressive behavior.
- Distributed simulation.
- Multi-world persistence.
- Player relationship modeling.

These are possible extensions, not commitments to implement every capability.

New modules must follow the global principles, ownership rules, and interface requirements.

# 26. Architecture Validation Requirements

The global architecture must eventually be evaluated through integrated tests.

At minimum, the following scenarios must be supported by future test specifications.

### Scenario A — Different Interpretations of One Event

Two characters receive information about the same objective event.

They possess different histories and beliefs.

Expected result:

- The event remains one objective occurrence.
- Each character has separate information and interpretation.
- Their memories and beliefs may differ.
- No global knowledge leakage occurs.

### Scenario B — Social Context in a Tavern

A group of soldiers gathers in a tavern after a battle.

Expected result:

- One shared social context is established.
- Participants are explicitly identified.
- Individual characters interpret the situation differently.
- Their reactions depend on personal state and relationships.
- Social consequences can persist.

### Scenario C — Autonomous Relationship Development

Two characters repeatedly interact without direct player involvement.

Expected result:

- Relevant interactions are recorded.
- Relationship state changes through defined mechanisms.
- Changes remain persistent.
- Different relationship histories produce different future behavior.

### Scenario D — Off-Screen World Activity

The player leaves a settlement.

Characters continue selected activities through background simulation.

Expected result:

- Relevant world processes continue.
- Important consequences are preserved.
- Simulation fidelity may decrease.
- Re-entry does not silently reset world history.

### Scenario E — Model Replacement

A character is processed by a different LLM adapter.

Expected result:

- Character identity remains intact.
- Persistent memory remains accessible.
- Relationship history remains intact.
- World history remains unchanged.
- Model-specific behavior may differ without redefining authoritative state.

### Scenario F — Invalid Autonomous Action

A character proposes an action that violates its capabilities or the environment's rules.

Expected result:

- The action is rejected or deferred.
- No unauthorized world-state modification occurs.
- The result is recorded for diagnostics.
- The character may reassess its decision.

### Scenario G — Processing Failure

A model request fails while an important world event is being processed.

Expected result:

- The objective event remains preserved.
- Unrelated authoritative state remains intact.
- Optional reasoning may be deferred or replaced.
- Recovery follows the relevant subsystem contract.

# 27. Architecture Decisions Deferred to Later Documents

This document deliberately does not finalize several implementation questions.

They require more detailed specifications and evidence.

| Topic | Future specification |
|---|---|
| Exact character data structures | Character Entity Model |
| Identity representation | Identity Core |
| Cognitive processing algorithms | Cognitive Architecture |
| Memory data structures | Memory Architecture |
| Event schema and lifecycle | World Event System |
| Event ordering and delivery guarantees | Event Infrastructure |
| Relationship representation | Relationship Dynamics |
| Shared context schema | Shared Social Context |
| Goal prioritization algorithm | Goal Management |
| Action protocol | Action Engine |
| Narrative arbitration | Narrative Coordination |
| Scheduler algorithm | Simulation Scheduling |
| Adaptive reasoning levels | Adaptive Computational Depth |
| Storage transactions | Persistence Architecture |
| Concurrency strategy | Engineering and Runtime Specifications |
| Game-engine communication protocol | Game Engine Interface |
| LLM request and response contracts | LLM Abstraction |

A detailed mechanism must not be invented independently in multiple documents.

Its canonical definition must exist in one designated specification and be referenced elsewhere.

# 28. Architecture Acceptance Conditions

The global architecture may be considered structurally approved when:

1. Every major domain has a defined responsibility.
2. Authoritative state ownership is explicit.
3. World truth and character knowledge are separated.
4. Command and event semantics are distinguished.
5. Individual and collective state are separated.
6. Core event and information flows are documented.
7. Computational orchestration does not own simulation semantics.
8. Narrative coordination has explicit boundaries.
9. Model integration is replaceable.
10. Persistence and observability responsibilities are defined.
11. Major dependencies are traceable.
12. No unresolved architectural contradiction violates the approved principles.

Approval of this document does not imply that every subsystem has been fully specified or implemented.

# 29. Document Maintenance

This document is the central global architecture reference.

Subsequent component specifications must reference the relevant architectural domains and responsibilities established here.

If a new specification introduces a change to global subsystem boundaries, state ownership, or cross-domain information flow, this document must be reviewed.

Major architectural changes must be recorded through an Architecture Decision Record.

Component identifiers and interface identifiers must be assigned through the appropriate registries rather than invented independently in individual specifications.

# 30. Final Statement

VITA-NPS11 must operate as a coordinated architecture of persistent characters, authoritative world state, individual cognition, social relationships, autonomous actions, and evolving consequences.

Its subsystems must cooperate without losing their individual responsibilities.

The world must provide objective events.

Characters must perceive and interpret information individually.

Memory must preserve relevant experience.

Motivations and goals must influence decisions.

Actions must pass validation before changing the world.

Social dynamics must connect individual behavior with collective processes.

Narrative coordination must preserve meaningful structure.

Computational orchestration must make the system viable at scale.

The architecture must preserve these relationships across time, model changes, runtime reconstruction, and different game environments.

**VITA-NPS11 is not designed around the question of how to make an NPC answer the player. It is designed around the larger question of how to make a persistent world of interacting digital entities function coherently.**

---

**Document ID:** VITA-DOC-003  
**Version:** 0.1.0  
**Status:** DRAFT  
**Parent documents:** VITA-DOC-000, VITA-DOC-001, VITA-DOC-002  
**Next document:** VITA-DOC-004 — System Boundaries and Responsibilities
