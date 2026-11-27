# VITA-NPS11 — SYSTEM BOUNDARIES AND RESPONSIBILITIES

**Project:** VITA-NPS11  
**Document ID:** VITA-DOC-004  
**Document version:** 0.1.0  
**Status:** DRAFT  
**Author:** Хальвита Евгений Александрович (HALVITA)  
**Document type:** Architectural Responsibility and Boundary Specification

**Parent documents:**
- VITA-DOC-000 — Architecture Master Index
- VITA-DOC-001 — System Vision and Scope
- VITA-DOC-002 — Architectural Principles
- VITA-DOC-003 — Global System Architecture

---

# 1. Document Purpose

This document defines the responsibility boundaries between VITA-NPS11 subsystems.

Its primary objective is to prevent ambiguous ownership, uncontrolled cross-module modification, duplicated functionality, and circular dependencies.

Every subsystem must have:

- A clearly defined responsibility.
- Explicit input categories.
- Explicit output categories.
- Authoritative state ownership where applicable.
- Permitted operations.
- Prohibited operations.
- Defined dependencies.
- Defined communication boundaries.
- Failure and recovery expectations.

The architecture must not rely on informal assumptions about which subsystem is responsible for a particular operation.

If two modules appear to own the same state or operation, their responsibilities must be clarified before implementation.

# 2. Boundary Definition Principles

The following rules apply to all subsystems.

## 2.1 Single Authoritative Owner

Each authoritative state category MUST have one designated owner.

Other subsystems may request changes through documented interfaces but MUST NOT directly overwrite that state.

## 2.2 Explicit Responsibility

Each subsystem MUST have a documented responsibility.

A module SHOULD NOT accumulate unrelated functionality merely because the implementation would be convenient.

## 2.3 No Hidden State Modification

Subsystems MUST NOT silently modify the authoritative state of other subsystems.

Any cross-domain modification must occur through an explicit command, event, or interface contract.

## 2.4 Separation of Observation and Interpretation

Receiving information and interpreting that information are separate operations.

Perception determines what information is accessible.

Cognition determines how that information is interpreted.

Memory determines what experience is retained.

Knowledge and Belief determine what the character considers known or plausible.

These operations MUST NOT be collapsed into one undifferentiated process.

## 2.5 Separation of Proposal and Execution

A proposed action is not an executed action.

A decision is not a world-state transition.

Only the authorized execution path may produce an accepted world change.

## 2.6 Separation of Objective and Subjective State

Objective world state and individual character state must remain distinct.

A character may misunderstand an event.

A character may believe something false.

A character may remember an event incorrectly or incompletely.

These conditions must not alter objective world history.

## 2.7 Explicit Dependency Direction

Subsystem dependencies MUST be documented.

Circular dependencies SHOULD be avoided.

Where two domains require mutual information, communication should use explicit interfaces, events, or shared contracts rather than uncontrolled direct access.

# 3. Responsibility Classification

For this document, subsystem responsibilities are divided into five categories.

| Category | Meaning |
|---|---|
| OWN | Owns and controls authoritative state |
| READ | May read information through an authorized interface |
| REQUEST | May request an operation from another subsystem |
| EMIT | May publish events or structured outputs |
| FORBIDDEN | Must not perform the specified operation |

A subsystem may occupy several categories simultaneously.

For example, the Decision Engine owns its decision records, reads character goals, and requests action execution from the Action Engine.

It does not own the resulting world-state change.

# 4. Character Identity and State Boundaries

## 4.1 Character Identity System

**Responsibility**

Maintains the persistent identity of each character.

**OWN**
- Stable character identifier.
- Identity record.
- Identity version.
- Identity continuity references.
- Identity adaptation metadata.

**READ**
- Relevant character state.
- Authorized identity configuration.
- Persistent identity history.

**REQUEST**
- Identity migration.
- Authorized identity adaptation.
- Character initialization or archival.

**EMIT**
- CharacterCreated.
- CharacterIdentityUpdated.
- CharacterIdentityMigrated.

**FORBIDDEN**
- Directly modifying objective world state.
- Rewriting character memory.
- Determining relationship values.
- Executing actions.
- Generating arbitrary world events.

**Boundary rule**

Identity defines which persistent character is being processed.

It does not define every temporary condition, thought, memory, or decision of that character.

## 4.2 Character State System

**Responsibility**

Maintains the current internal state of a character.

**OWN**
- Current state variables assigned to this subsystem.
- Temporary conditions.
- Persistent state attributes within its domain.
- State transition records.

**READ**
- Character identity.
- Validated environmental information.
- Authorized memory and goal summaries.

**REQUEST**
- State updates from authorized subsystem interfaces.

**EMIT**
- CharacterStateChanged.
- CharacterConditionUpdated.

**FORBIDDEN**
- Rewriting stable identity.
- Creating objective world events without authorization.
- Changing another character's state directly.
- Treating generated model output as validated state.

**Boundary rule**

Identity answers who the character is.

Character State answers what condition the character is currently in.

## 4.3 Character Lifecycle

**Responsibility**

Coordinates character initialization, activation, suspension, recovery, and termination.

Lifecycle coordination is not equivalent to owning identity or memory.

**OWN**
- Lifecycle status.
- Activation status.
- Initialization progress.
- Suspension and recovery state.

**READ**
- Character identity.
- Character state.
- Persistence status.
- Scheduler state.

**REQUEST**
- Character initialization.
- State restoration.
- Processing activation.
- Archival or termination procedures.

**EMIT**
- CharacterActivated.
- CharacterSuspended.
- CharacterRestored.
- CharacterTerminated.

**FORBIDDEN**
- Silently deleting identity or memory.
- Treating computational inactivity as death.
- Modifying objective world state without a validated world operation.

# 5. Perception and Cognition Boundaries

## 5.1 Perception System

**Responsibility**

Determines which information is accessible to a character.

**OWN**
- Perceptual observation records.
- Observation metadata.
- Perception-specific filtering state.
- Perceptual access results.

**READ**
- World observations.
- Spatial information.
- Event information.
- Social context.
- Communication channels.
- Character perceptual capabilities.

**REQUEST**
- Additional observations.
- Authorized information retrieval.
- Perceptual updates.

**EMIT**
- CharacterObservedEvent.
- InformationReceived.
- PerceptionUpdated.

**FORBIDDEN**
- Deciding that an observation is objectively true.
- Rewriting objective world history.
- Directly modifying relationship state.
- Making final decisions.
- Executing actions.

**Boundary rule**

Perception establishes accessibility, not truth or understanding.

A character may see a person entering a room without knowing that person's identity.

## 5.2 Individual Cognition System

**Responsibility**

Interprets available information in the context of individual character state.

**OWN**
- Cognitive processing records.
- Situation assessments.
- Interpretation results.
- Inference records.
- Cognitive uncertainty estimates.

**READ**
- Perceptual observations.
- Identity.
- Character state.
- Memories.
- Knowledge and beliefs.
- Social context.
- Active goals.

**REQUEST**
- Memory retrieval.
- Knowledge evaluation.
- Additional perception.
- Reasoning assistance.

**EMIT**
- SituationInterpreted.
- InferenceGenerated.
- CognitiveAssessmentUpdated.

**FORBIDDEN**
- Declaring an interpretation to be objective world truth.
- Writing directly into another character's mind.
- Executing world actions.
- Rewriting the objective event ledger.

**Boundary rule**

Cognition produces an interpretation.

The interpretation may be incomplete, uncertain, or incorrect.

## 5.3 Knowledge and Belief System

**Responsibility**

Maintains what a character knows, believes, suspects, or considers uncertain.

**OWN**
- Individual knowledge records.
- Individual belief records.
- Confidence values.
- Evidence associations.
- Belief revision history.

**READ**
- Perceptual observations.
- Cognitive interpretations.
- Memory records.
- Social information.
- Source provenance.

**REQUEST**
- Evidence evaluation.
- Belief revision.
- Knowledge retrieval.

**EMIT**
- BeliefFormed.
- BeliefUpdated.
- BeliefContradicted.
- KnowledgeAcquired.

**FORBIDDEN**
- Modifying objective world truth.
- Treating rumors as verified facts automatically.
- Assuming that all characters share identical knowledge.
- Rewriting memories without an explicit memory operation.

**Boundary rule**

Memory records experience.

Knowledge and Belief represent the character's current informational position.

They are related but not identical.

# 6. Memory and Experience Boundaries

## 6.1 Character Memory System

**Responsibility**

Stores and retrieves individual character experiences.

**OWN**
- Episodic memories.
- Social memories.
- Identity-related autobiographical records where assigned.
- Memory metadata.
- Memory associations.
- Memory consolidation state.

**READ**
- Validated character observations.
- Relevant objective event references.
- Character identity.
- Authorized cognitive assessments.
- Relationship context.

**REQUEST**
- Memory retrieval.
- Memory consolidation.
- Memory correction or annotation.
- Memory archival.

**EMIT**
- MemoryCreated.
- MemoryRetrieved.
- MemoryConsolidated.
- MemoryUpdated.

**FORBIDDEN**
- Modifying objective event history.
- Creating a false objective world event.
- Directly changing another character's memory.
- Treating a generated summary as an unquestionable replacement for source records.

**Boundary rule**

A memory is a character-specific record of experience.

It may reference an objective event without becoming the event itself.

## 6.2 Information Provenance

**Responsibility**

Tracks the origin and credibility of information.

**OWN**
- Source references.
- Transmission history.
- Evidence metadata.
- Provenance associations.
- Credibility assessment metadata where assigned.

**READ**
- Event records.
- Observations.
- Communications.
- Memory references.
- Social information.

**REQUEST**
- Source verification.
- Provenance lookup.
- Evidence comparison.

**EMIT**
- InformationSourceLinked.
- ProvenanceUpdated.
- EvidenceEvaluated.

**FORBIDDEN**
- Declaring objective world truth independently.
- Silently changing the content of source records.
- Converting unverified information into verified information without evidence.

**Boundary rule**

Information provenance answers where information came from and how it reached the character.

It does not guarantee that the information is true.

# 7. Motivation, Goals and Decision Boundaries

## 7.1 Motivation System

**Responsibility**

Maintains the motivational factors influencing character behavior.

**OWN**
- Needs.
- Drives.
- Desires.
- Preferences.
- Motivational priorities.
- Motivational conflict state.

**READ**
- Character state.
- Identity.
- Memory-derived experience.
- Knowledge and beliefs.
- Social and environmental conditions.

**REQUEST**
- Goal evaluation.
- Motivation reassessment.
- State-dependent motivational updates.

**EMIT**
- MotivationChanged.
- NeedThresholdReached.
- MotivationalConflictDetected.

**FORBIDDEN**
- Executing actions.
- Directly changing objective world state.
- Rewriting identity without an authorized identity operation.
- Treating one temporary motivation as the character's entire personality.

**Boundary rule**

Motivation explains why an objective may matter to a character.

It does not determine the final action by itself.

## 7.2 Goal Management System

**Responsibility**

Maintains the goals pursued by a character.

**OWN**
- Goal records.
- Goal priorities.
- Goal dependencies.
- Goal progress.
- Goal lifecycle.
- Goal completion and abandonment status.

**READ**
- Motivations.
- Character state.
- World information.
- Knowledge and beliefs.
- Active social conditions.
- Narrative constraints.

**REQUEST**
- Goal creation.
- Goal prioritization.
- Goal reassessment.
- Goal suspension or termination.

**EMIT**
- GoalCreated.
- GoalUpdated.
- GoalCompleted.
- GoalAbandoned.
- GoalBlocked.

**FORBIDDEN**
- Executing actions directly.
- Changing world state.
- Assuming a goal is completed merely because an LLM generated a completion statement.
- Silently deleting unresolved goals.

**Boundary rule**

A goal describes an intended outcome.

It does not prove that the outcome has occurred.

## 7.3 Decision Engine

**Responsibility**

Evaluates available options and selects a proposed course of action.

**OWN**
- Decision records.
- Candidate action evaluations.
- Decision rationale metadata.
- Decision confidence or uncertainty metadata.

**READ**
- Goals.
- Motivations.
- Character state.
- Knowledge and beliefs.
- Memories.
- Available capabilities.
- Environmental constraints.
- Narrative constraints.

**REQUEST**
- Candidate action evaluation.
- Action validation.
- Additional reasoning.
- Information retrieval.

**EMIT**
- DecisionProposed.
- DecisionRevised.
- DecisionCancelled.

**FORBIDDEN**
- Directly executing world actions.
- Modifying objective world state.
- Treating a proposed action as a completed event.
- Bypassing the Action Engine.

**Boundary rule**

Decision Engine answers:

"What should the character attempt to do?"

It does not answer:

"Did the world accept and execute that action?"

# 8. Action and World Boundaries

## 8.1 Action Engine

**Responsibility**

Coordinates the execution of validated action requests.

**OWN**
- Action request lifecycle.
- Action execution status.
- Action validation records.
- Execution results.
- Failure and cancellation records.

**READ**
- Proposed decisions.
- Character capabilities.
- World constraints.
- Relevant target state.
- Action permissions.

**REQUEST**
- World operations.
- Engine operations.
- Interaction execution.
- Resource changes through authorized interfaces.

**EMIT**
- ActionAccepted.
- ActionRejected.
- ActionStarted.
- ActionCompleted.
- ActionFailed.
- ActionCancelled.

**FORBIDDEN**
- Arbitrary direct database modification of world state.
- Executing unauthorized actions.
- Treating failed operations as successful.
- Bypassing capability checks.

**Boundary rule**

The Action Engine coordinates the attempt and execution lifecycle.

The authoritative world owner determines whether the resulting world transition is valid.

## 8.2 World State System

**Responsibility**

Maintains objective simulated world state.

**OWN**
- World entities.
- Environmental conditions.
- Object states.
- Locations.
- Ownership.
- Resource states.
- Validated world transitions.

**READ**
- Authorized action requests.
- Environmental rules.
- Existing world state.
- Relevant event references.

**REQUEST**
- External engine synchronization.
- Persistence operations.
- Event recording.

**EMIT**
- WorldStateChanged.
- ObjectStateChanged.
- OwnershipChanged.
- EnvironmentChanged.

**FORBIDDEN**
- Writing character memories.
- Assigning character beliefs.
- Making social interpretations.
- Rewriting narrative history.

**Boundary rule**

World State represents what is objectively true within the simulation.

It does not represent what each character believes to be true.

## 8.3 World Event System

**Responsibility**

Maintains the lifecycle and objective history of world events.

**OWN**
- Objective event records.
- Event identifiers.
- Event ordering metadata.
- Event causality references.
- Event processing status.

**READ**
- Validated world transitions.
- Authorized event sources.
- Relevant entity references.

**REQUEST**
- Event validation.
- Event persistence.
- Event distribution.

**EMIT**
- WorldEventRecorded.
- WorldEventPublished.
- WorldEventProcessingFailed.

**FORBIDDEN**
- Creating objective events from unvalidated action proposals.
- Rewriting an event without an explicit correction procedure.
- Assuming that every character has observed every event.
- Replacing character-specific memory with objective history.

**Boundary rule**

The World Event System records objective occurrences.

Perception and information distribution determine who can learn about them.

# 9. Social System Boundaries

## 9.1 Social Context Field

**Responsibility**

Represents a shared social situation affecting a defined scope of entities.

**OWN**
- Social context records.
- Context scope.
- Context lifetime.
- Participant associations.
- Shared situational factors.
- Context version and change history.

**READ**
- Relevant world events.
- Participant information.
- Group state.
- Environmental conditions.
- Social activity.

**REQUEST**
- Context creation.
- Context update.
- Context closure.
- Participant reassessment.

**EMIT**
- SocialContextCreated.
- SocialContextUpdated.
- SocialContextClosed.
- ParticipantEnteredContext.
- ParticipantLeftContext.

**FORBIDDEN**
- Assigning identical beliefs to all participants.
- Writing directly into individual memories.
- Forcing identical emotional or behavioral reactions.
- Treating context membership as proof of awareness.

**Boundary rule**

SCF owns the shared situational representation.

Each character owns its individual interpretation.

## 9.2 Autonomous Relationship Dynamics

**Responsibility**

Maintains persistent relationships between entities.

**OWN**
- Relationship records.
- Relationship direction.
- Relationship history.
- Trust and distrust dimensions.
- Cooperation and hostility dimensions.
- Relationship transition metadata.

**READ**
- Interactions.
- Character memories.
- Social context.
- Relevant reputation and communication information.

**REQUEST**
- Relationship evaluation.
- Relationship transition.
- Relationship history retrieval.

**EMIT**
- RelationshipCreated.
- RelationshipChanged.
- RelationshipStrengthened.
- RelationshipWeakened.
- RelationshipTerminated.

**FORBIDDEN**
- Modifying individual memories directly.
- Assuming reciprocal relationships are identical.
- Treating one interaction as sufficient evidence for every long-term relationship change.
- Rewriting objective world events.

**Boundary rule**

Relationships are social state, not simple character attributes.

A relationship must preserve directionality, history, and context.

## 9.3 Social Information and Reputation System

**Responsibility**

Coordinates information exchange and socially distributed assessments.

**OWN**
- Reputation records.
- Rumor propagation state.
- Social information distribution records.
- Source and transmission references.

**READ**
- Objective events.
- Character communications.
- Group information channels.
- Provenance records.

**REQUEST**
- Information distribution.
- Reputation evaluation.
- Source credibility assessment.

**EMIT**
- RumorCreated.
- RumorTransmitted.
- ReputationChanged.
- SocialInformationPublished.

**FORBIDDEN**
- Declaring rumors objectively true.
- Giving all characters universal access to all information.
- Directly rewriting character beliefs.

**Boundary rule**

Social Information determines what information circulates.

Individual Knowledge and Belief determines what a character accepts.

## 9.4 Collective Entity System

**Responsibility**

Maintains groups and organizations as persistent entities.

**OWN**
- Group identity.
- Membership.
- Collective goals.
- Organizational state.
- Organizational relationships.
- Collective resources where assigned.

**READ**
- Individual character state.
- Relationship state.
- World conditions.
- Social information.
- Group history.

**REQUEST**
- Membership changes.
- Group decisions.
- Organizational actions.
- Collective state transitions.

**EMIT**
- GroupCreated.
- MemberJoined.
- MemberLeft.
- GroupGoalChanged.
- OrganizationChanged.

**FORBIDDEN**
- Replacing individual character identity.
- Assuming all members share the same beliefs.
- Directly controlling all member decisions.
- Rewriting individual memories.

**Boundary rule**

A group is a persistent collective entity.

It does not eliminate the autonomy or identity of its members.

# 10. Narrative and Computational Boundaries

## 10.1 Narrative Coordination System

**Responsibility**

Coordinates simulation behavior with authored narrative requirements.

**OWN**
- Narrative constraints.
- Story-state metadata.
- Protected event requirements.
- Narrative relevance assessments.
- Narrative coordination records.

**READ**
- World state.
- World events.
- Character state.
- Goals.
- Social conditions.
- Player progress where available.

**REQUEST**
- Event prioritization.
- Action constraint evaluation.
- Narrative presentation.
- Authorized simulation coordination.

**EMIT**
- NarrativeConstraintActivated.
- NarrativeConditionSatisfied.
- NarrativeEventRelevant.
- NarrativeCoordinationUpdated.

**FORBIDDEN**
- Silently changing objective world history.
- Directly rewriting character memories.
- Declaring an unexecuted event to have occurred.
- Bypassing authoritative action validation.

**Boundary rule**

Narrative Coordination influences the permitted and relevant structure of the experience.

It does not own world truth.

## 10.2 Computational Orchestration System

**Responsibility**

Coordinates simulation execution and computational resource allocation.

**OWN**
- Task scheduling.
- Processing priorities.
- Execution queues.
- Computational budgets.
- Processing status.
- Simulation fidelity assignment.

**READ**
- Subsystem task requests.
- Workload estimates.
- Performance metrics.
- Simulation relevance.
- Resource availability.

**REQUEST**
- Processing execution.
- Model inference.
- Background tasks.
- State synchronization.
- Fidelity transitions.

**EMIT**
- TaskScheduled.
- TaskStarted.
- TaskCompleted.
- TaskDeferred.
- SimulationPriorityChanged.

**FORBIDDEN**
- Changing character beliefs for computational convenience.
- Deleting required memories to reduce workload without an authorized retention procedure.
- Silently discarding required world consequences.
- Treating reduced processing frequency as character death.
- Changing authoritative state owned by other subsystems.

**Boundary rule**

Computational Orchestration controls the allocation of processing.

It does not control the meaning of the simulation.

# 11. Infrastructure Boundaries

## 11.1 Persistence System

**Responsibility**

Provides durable storage and recovery capabilities.

**OWN**
- Storage operations.
- Serialization.
- Snapshot metadata.
- Schema version metadata.
- Migration execution records.
- Storage consistency metadata.

**READ**
- Authorized persistence requests.
- Data schemas.
- Version information.

**REQUEST**
- Storage writes.
- Reads.
- Transactions.
- Snapshot creation.
- Recovery operations.

**EMIT**
- PersistenceCommitted.
- PersistenceFailed.
- SnapshotCreated.
- MigrationCompleted.

**FORBIDDEN**
- Defining the semantic meaning of character memories.
- Independently changing game rules.
- Modifying simulation state without an authorized owner request.

**Boundary rule**

Persistence stores and retrieves data.

The owning subsystem defines what that data means.

## 11.2 Observability System

**Responsibility**

Collects diagnostic and evaluation information.

**OWN**
- Diagnostic records.
- Execution traces.
- Metrics.
- Performance measurements.
- Error reports.
- Evaluation datasets where assigned.

**READ**
- Structured events.
- Subsystem traces.
- Authorized state snapshots.
- Performance data.

**REQUEST**
- Diagnostic snapshots.
- Trace export.
- Evaluation runs.

**EMIT**
- DiagnosticAlert.
- PerformanceThresholdExceeded.
- EvaluationCompleted.

**FORBIDDEN**
- Modifying authoritative simulation state.
- Rewriting memory.
- Changing decisions.
- Treating diagnostic inference as objective world truth.

**Boundary rule**

Observability explains what the system did.

It does not control what the system is.

# 12. External Integration Boundaries

## 12.1 Game Engine Adapter

**Responsibility**

Translates between game-engine capabilities and VITA-NPS11 contracts.

**OWN**
- Adapter configuration.
- External entity mapping.
- Synchronization status.
- Adapter-specific communication state.

**READ**
- Authorized simulation commands.
- Engine responses.
- External event data.

**REQUEST**
- Engine actions.
- State synchronization.
- Environment queries.

**EMIT**
- EngineConnected.
- EngineDisconnected.
- ExternalEventReceived.
- EngineActionResultReceived.

**FORBIDDEN**
- Treating unvalidated external data as authoritative internal state.
- Directly rewriting character memories.
- Bypassing the World State System.

## 12.2 LLM Adapter

**Responsibility**

Provides model-independent access to generative inference capabilities.

**OWN**
- Provider configuration.
- Model endpoint metadata.
- Request lifecycle.
- Response parsing status.
- Provider error state.
- Model version metadata.

**READ**
- Authorized inference requests.
- Model capability descriptions.
- Response constraints.

**REQUEST**
- Inference execution.
- Model capability discovery where supported.

**EMIT**
- InferenceRequested.
- InferenceCompleted.
- InferenceFailed.
- ModelUnavailable.

**FORBIDDEN**
- Modifying authoritative world state.
- Writing directly into persistent character memory.
- Executing actions.
- Assigning authoritative identity.
- Treating generated content as validated fact.

**Boundary rule**

The LLM Adapter provides inference.

The receiving subsystem remains responsible for evaluating and accepting its output.

# 13. Responsibility Matrix

The following matrix summarizes the most important ownership boundaries.

| State or operation | Authoritative owner | Other modules may |
|---|---|---|
| Character identity | Identity System | Read, request authorized migration |
| Character condition | Character State | Read, request updates |
| Perceptual observation | Perception | Read authorized observation |
| Interpretation | Cognition | Consume interpretation |
| Memory | Memory | Request retrieval or recording |
| Belief | Knowledge and Belief | Submit evidence |
| Motivation | Motivation | Provide contextual inputs |
| Goal | Goal Management | Submit constraints or requests |
| Decision | Decision Engine | Validate or consume proposal |
| Action execution | Action Engine | Submit action request |
| Objective world state | World State | Submit validated operation |
| Objective event history | World Event System | Publish or consume event |
| Shared social context | SCF | Submit context-relevant changes |
| Relationship | ARD | Submit interaction evidence |
| Reputation | Social Information | Submit relevant evidence |
| Group state | Collective Entity System | Request collective operations |
| Narrative constraints | Narrative Coordination | Read or submit conditions |
| Scheduling | Computational Orchestration | Submit processing tasks |
| Durable storage | Persistence | Request authorized storage |
| Diagnostics | Observability | Publish traces and metrics |

# 14. Cross-Subsystem Operation Contracts

The following operations demonstrate how responsibility boundaries work in practice.

## 14.1 Character Witnesses an Event

1. World Event System records an objective event.
2. Perception System evaluates whether the character could observe it.
3. Perception produces an observation.
4. Cognition interprets the observation.
5. Memory may record the experience.
6. Knowledge and Belief may update based on the evidence.
7. Motivation and goals may be reassessed.
8. Decision Engine may generate a new action proposal.

No subsystem may skip the relevant validation boundaries.

## 14.2 Character Receives a Rumor

1. Social Information distributes a rumor through an authorized channel.
2. Provenance metadata identifies its source and transmission path.
3. Perception determines whether the character receives it.
4. Cognition interprets the information.
5. Knowledge and Belief evaluate its credibility.
6. Memory may retain the received information.
7. Future decisions may be influenced by the resulting belief.

The rumor does not become an objective event merely because it was received.

## 14.3 Character Changes Its Relationship

1. A social interaction occurs.
2. The interaction is validated and recorded.
3. Relevant characters may receive information about it.
4. Memory records individual experiences.
5. Relationship Dynamics evaluates the evidence.
6. Relationship state may change.
7. The change is persisted.
8. Future decisions may use the updated relationship.

The system must not assume that both participants interpret the interaction identically.

## 14.4 Character Attempts an Invalid Action

1. Decision Engine proposes an action.
2. Action Engine checks capabilities and constraints.
3. The action is rejected or deferred.
4. No unauthorized world-state transition occurs.
5. The failure is recorded.
6. Cognition and Decision Engine may reassess.

## 14.5 Shared Context Changes

1. A relevant world or social event occurs.
2. SCF evaluates the affected context.
3. Context state is updated.
4. Relevant participants are identified.
5. Individual perception receives context information according to access rules.
6. Each character interprets the situation separately.
7. Individual reactions may differ.

# 15. Forbidden Dependency Patterns

The following patterns are architecturally prohibited unless a documented exception is approved.

## 15.1 Direct Cross-Ownership Writes

Example:

The Dialogue Generator directly changes relationship state.

Problem:

It bypasses the Relationship System's evidence and transition rules.

Required alternative:

Dialogue is recorded as an interaction result. Relationship Dynamics evaluates the evidence.

## 15.2 LLM as Universal Authority

Example:

The LLM decides that a character has completed a quest and directly modifies the world database.

Problem:

Generated content bypasses objective state validation.

Required alternative:

The LLM produces a proposal. Goal Management and Action Engine evaluate it. World State applies accepted consequences.

## 15.3 Shared Memory for All Characters

Example:

All characters read one unrestricted global memory store.

Problem:

It creates knowledge leakage and destroys individual informational boundaries.

Required alternative:

Objective event history remains global. Individual memory and knowledge remain character-specific.

## 15.4 Narrative Override of World Truth

Example:

Narrative Coordination silently changes a recorded event because the original result conflicts with a desired plot.

Problem:

It destroys causal continuity.

Required alternative:

Narrative constraints must be applied through explicit, validated operations before execution or through a documented correction mechanism.

## 15.5 Scheduler as Simulation Authority

Example:

The Scheduler removes a character's goals and memories because the character is computationally inactive.

Problem:

Computational optimization changes semantic character state.

Required alternative:

The Scheduler reduces processing frequency or selects an approved lower-fidelity representation while preserving required state and consequences.

## 15.6 Circular Module Control

Example:

Cognition directly controls Goals, Goals directly control Cognition, and both modify each other's state.

Problem:

The result is ambiguous ownership and uncontrolled recursion.

Required alternative:

Use explicit requests, state transitions, and events with defined processing boundaries.

# 16. Dependency Direction Rules

The following rules govern module communication.

1. A module may read another module's state only through an authorized interface.
2. A module may request changes to another module's state only through its documented command contract.
3. A module must not rely on undocumented internal implementation details.
4. Shared data structures must have an explicit schema owner.
5. Events must have an identifiable source and defined semantics.
6. Cyclic information exchange must be coordinated through explicit processing stages.
7. Long-running inference must not block authoritative state ownership.
8. Failure in an optional dependency must not automatically invalidate unrelated authoritative state.

Where two subsystems require information from one another, the dependency must be examined carefully.

Mutual conceptual relevance does not justify unrestricted mutual control.

# 17. Boundary Enforcement

Architectural boundaries must eventually be enforced through implementation mechanisms.

Potential enforcement mechanisms include:

- Explicit interfaces.
- Typed request and response contracts.
- Domain-specific service boundaries.
- Command handlers.
- Event subscriptions.
- Access-control rules.
- Database ownership restrictions.
- Transaction boundaries.
- Automated architecture tests.
- Static dependency checks.
- Runtime validation.

The exact mechanisms depend on the eventual implementation topology.

However, boundary enforcement must not depend solely on developer discipline or comments.

Important architectural restrictions should be testable.

# 18. Boundary Violation Handling

A boundary violation occurs when a subsystem performs an operation outside its authorized responsibility.

Examples:

- A model response modifies authoritative state without validation.
- A character receives information it could not access.
- A dialogue subsystem changes a relationship directly.
- A scheduler deletes required persistent information.
- A narrative operation rewrites objective event history.
- A module writes into another domain's database tables.

The system should:

1. Detect the violation where possible.
2. Reject unauthorized operations.
3. Record diagnostic information.
4. Preserve unaffected authoritative state.
5. Provide a traceable failure result.
6. Allow an authorized recovery procedure.

A violation must not be silently accepted merely because it produces a plausible result.

# 19. Architectural Exceptions

An exception may be necessary when a specific implementation requirement cannot be satisfied through the existing boundaries.

Every exception must document:

- The affected subsystem.
- The violated rule.
- The technical reason.
- The expected consequences.
- The alternative solutions considered.
- The mitigation strategy.
- The verification method.
- The approving Architecture Decision Record.

Temporary implementation shortcuts must not silently become permanent architectural rules.

# 20. Boundary Verification Scenarios

The following scenarios must become part of the future architecture test suite.

| Test ID | Scenario | Expected result |
|---|---|---|
| BND-001 | LLM attempts direct world modification | Rejected |
| BND-002 | Dialogue subsystem attempts direct relationship write | Rejected |
| BND-003 | Character receives inaccessible event information | Rejected or filtered |
| BND-004 | Narrative subsystem attempts history rewrite | Rejected without correction procedure |
| BND-005 | Scheduler reduces processing frequency | Identity and required state preserved |
| BND-006 | Decision proposal is not executed | No world transition |
| BND-007 | Rumor is received | Not automatically treated as objective fact |
| BND-008 | Two characters receive one shared context | Individual interpretations remain separate |
| BND-009 | Storage operation fails | No false durable-commit confirmation |
| BND-010 | Optional LLM service fails | Unrelated authoritative state preserved |
| BND-011 | Relationship changes after interaction | Transition passes through ARD |
| BND-012 | Character memory references a world event | Objective event record remains unchanged |

# 21. Traceability to Architectural Principles

| Boundary requirement | Principle reference |
|---|---|
| Single authoritative owner | PR-015 |
| Individual interpretation | PR-004 |
| World truth and character knowledge separation | PR-003 |
| Causal event continuity | PR-005 |
| Persistent experience | PR-006 |
| Bounded autonomy | PR-007 |
| Social individuality | PR-009 |
| Shared context, individual interpretation | PR-010 |
| Narrative compatibility | PR-011 |
| Computational proportionality | PR-024 |
| Model independence | PR-014 |
| Explicit module contracts | PR-016, PR-017 |
| Persistent data integrity | PR-018 |
| Observability | PR-019 |
| Verifiable functionality | PR-020 |
| Controlled uncertainty | PR-021 |
| Graceful degradation | PR-022 |
| Reversible and traceable change | PR-023 |

# 22. Acceptance Conditions

This document may be considered structurally approved when:

1. Every major subsystem has a defined responsibility.
2. Authoritative state ownership is unambiguous.
3. Permitted and prohibited operations are documented.
4. Cross-subsystem communication has explicit boundaries.
5. Command and event semantics are preserved.
6. Individual and collective state remain distinct.
7. World truth and subjective knowledge remain separate.
8. LLM output cannot bypass authoritative validation.
9. Computational optimization cannot silently erase required semantic state.
10. Boundary violations can be detected and tested.
11. Dependencies are consistent with VITA-DOC-003.
12. No unresolved contradiction violates the principles in VITA-DOC-002.

# 23. Document Maintenance

This document defines the responsibility boundaries for VITA-NPS11.

Detailed input and output contracts will be specified in interface documents.

Detailed state structures will be specified in schema documents.

Detailed algorithms will be specified in component documents.

If a component requires a responsibility change, the change must be reflected in this document and in the Architecture Master Index where necessary.

Previously assigned document identifiers must remain stable.

---

# Final Statement

VITA-NPS11 must not become a system in which every module can modify everything.

Its architecture depends on explicit responsibility, controlled communication, and verifiable state transitions.

A character's memory must not become world history.

A generated response must not become an executed action.

A shared social context must not become a shared mind.

A computational optimization must not become an identity reset.

A narrative requirement must not silently rewrite causality.

The system must preserve the autonomy of its entities while preserving the integrity of the world in which they exist.

**The more autonomous the system becomes, the more explicit its boundaries must be.**

---

**Document ID:** VITA-DOC-004  
**Version:** 0.1.0  
**Status:** DRAFT  
**Parent documents:** VITA-DOC-000, VITA-DOC-001, VITA-DOC-002, VITA-DOC-003  
**Next document:** VITA-DOC-005 — SYSTEM GLOSSARY AND CANONICAL TERMINOLOGY
