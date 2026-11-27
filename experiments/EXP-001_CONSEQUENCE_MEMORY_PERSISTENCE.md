# VITA-EXP-001 — CONSEQUENCE MEMORY PERSISTENCE

**Experiment ID:** `VITA-EXP-001`  
**Version:** `0.1.1`  
**Status:** `COMPLETED — INITIAL DETERMINISTIC VALIDATION`  
**Project:** `VITA-NPS11`  
**Author:** Хальвита Евгений Александрович (HALVITA)  
**Execution:** GitHub Actions (`VITA-NPS11 EXP-001`)  
**Result artifact:** `experiments/results/EXP-001/exp001-results.json`

---

## 1. Purpose

This experiment evaluates whether character-specific memory traces, retrieved after a simulated time interval, can influence later deterministic decisions concerning the character associated with a remembered event.

The experiment isolates one mechanism:

```text
World Event
    ↓
Individual Perception
    ↓
Stored Memory Trace
    ↓
Memory Retrieval
    ↓
Evidence Score
    ↓
Decision
```

The objective is to validate the operational connection between an objective world event, individual perception, memory storage, memory retrieval, and a subsequent decision.

This experiment does not attempt to validate general NPC autonomy, human-like cognition, emotional experience, consciousness, or a complete social simulation.

## 2. Research Question

Can different character-specific records of the same objective world event produce different evidence scores and different subsequent decisions after a simulated 30-day interval?

The experiment also examines whether the implemented temporal decay and role/source weighting mechanisms produce distinguishable memory scores under the selected scenario parameters.

## 3. Hypothesis

**H-EXP001:** If two characters retain different perspective-bound memory traces of the same objective event, and those traces are evaluated using different role and source weights, then retrieving those traces later can produce different evidence scores and, consequently, different deterministic decisions.

The hypothesis concerns a software mechanism and its observable outputs. It is not a claim about human memory, psychological validity, or the presence of human-like cognition in digital characters.

## 4. Scenario

Three characters participate in one objective world event:

- **A — perpetrator:** abandons B during a retreat and takes the only available escape route.
- **B — victim:** is abandoned by A.
- **C — witness:** observes A leaving B behind.

The objective event occurs at:

`2026-01-01T12:00:00+00:00`

The later decision is evaluated at:

`2026-01-31T12:00:00+00:00`

The interval between the event and the decision is exactly 30 days.

B and C independently decide whether to cooperate with A.

A's perspective is also stored as a separate memory trace, but A is not included in the later decision comparison.

The scenario separates the objective event from the individual records associated with it. All three characters are connected to the same event, but their perception records preserve different participant perspectives.

## 5. Experimental Conditions

### 5.1. Control Condition

The deterministic decision engine receives:

- evidence score: `0.0`;
- recalled memory count: `0`.

B and C therefore receive the same no-evidence baseline input.

This control isolates the effect of the evidence score on the decision policy. It is not a separate simulation in which the memory subsystem is physically disabled.

### 5.2. Experimental Condition

The experiment retrieves memories independently for B and C at the decision timestamp.

The runner then:

1. selects retrieved records associated with the betrayal event;
2. filters records targeting character A;
3. obtains the maximum final score among the relevant records;
4. supplies that score to the deterministic decision engine.

The decision engine applies the same thresholds in both conditions:

| Evidence score | Decision |
|---|---|
| `score < 0.20` | `cooperate` |
| `0.20 ≤ score < 0.38` | `cautious` |
| `score ≥ 0.38` | `refuse` |

The number of recalled memories is recorded in the output, but it is not independently used by the current decision policy to select an action.

## 6. Implemented Memory-Scoring Model

The current implementation calculates memory strength using the following multiplicative model:

\[
S_{\mathrm{final}} =
S_{\mathrm{salience}}
\times C_{\mathrm{confidence}}
\times W_{\mathrm{role}}
\times W_{\mathrm{source}}
\times D_{\mathrm{temporal}}
\times F_{\mathrm{context}}
\]

Where:

- \(S_{\mathrm{salience}}\) — significance assigned to the memory;
- \(C_{\mathrm{confidence}}\) — confidence associated with the record;
- \(W_{\mathrm{role}}\) — participant-role weight;
- \(W_{\mathrm{source}}\) — information-source weight;
- \(D_{\mathrm{temporal}}\) — temporal decay factor;
- \(F_{\mathrm{context}}\) — context-matching factor.

### 6.1. Temporal Decay

The implementation uses exponential decay with a configurable half-life:

\[
D_{\mathrm{temporal}} =
e^{-\ln(2)\cdot \frac{t}{H}}
\]

Where:

- \(t\) — age of the memory in days;
- \(H\) — configured half-life in days.

The current default half-life is 30 days.

At exactly 30 days:

\[
D_{\mathrm{temporal}} = 0.5
\]

This means that, with all other factors held constant, the temporal component reduces the memory score to half of its initial value after one configured half-life.

### 6.2. Default Participant-Role Weights

| Participant role | Weight |
|---|---:|
| Victim | 1.00 |
| Perpetrator | 0.95 |
| Witness | 0.75 |
| Other present | 0.45 |
| Not a recorded participant | 1.00 |

### 6.3. Default Information-Source Weights

| Information source | Weight |
|---|---:|
| Direct | 1.00 |
| Witnessed | 0.90 |
| Testimony | 0.55 |
| Document | 0.70 |
| Inference | 0.40 |

### 6.4. Context Factors

| Context condition | Factor |
|---|---:|
| Matching tags | 1.00 |
| Mismatching tags | 0.55 |
| Context unspecified | 0.80 |

These values are configurable prototype coefficients. They are initial engineering parameters selected for experimentation, not empirically validated psychological constants or universal properties of memory.

## 7. Numerical Reconstruction

The scenario uses the following shared parameters:

- salience: `0.9`;
- confidence: `0.95`;
- temporal interval: 30 days;
- temporal decay factor: `0.5`;
- context factor: `1.0`.

### 7.1. Victim B

B has the following weights:

- role weight: `1.00`;
- source weight: `1.00`.

Calculation:

\[
0.9 \times 0.95 \times 1.00 \times 1.00 \times 0.50 \times 1.00
= 0.4275
\]

Result:

- evidence score: `0.4275`;
- decision: `refuse`.

The score exceeds the refusal threshold of `0.38`.

### 7.2. Witness C

C has the following weights:

- role weight: `0.75`;
- source weight: `0.90`.

Calculation:

\[
0.9 \times 0.95 \times 0.75 \times 0.90 \times 0.50 \times 1.00
= 0.2885625
\]

Result:

- evidence score: `0.2885625`;
- decision: `cautious`.

The score exceeds the caution threshold of `0.20`, but remains below the refusal threshold of `0.38`.

The calculated scores match the values recorded in the machine-readable experiment output.

## 8. Observed Results

| Measure | Result |
|---|---:|
| Event-chain validation | `true` |
| Stored memory traces | `3` |
| B recalled relevant memories | `1` |
| C recalled relevant memories | `1` |
| B evidence score | `0.4275` |
| C evidence score | `0.2885625` |
| B control decision | `cooperate` |
| C control decision | `cooperate` |
| B experimental decision | `refuse` |
| C experimental decision | `cautious` |
| Consequence Influence Score (CIS) | `0.75` |
| Decision Consistency (DC) | `1.00` |
| Decision Shift Rate | `1.00` |
| Decisions compared | `2` |

The complete machine-readable output is preserved at:

`experiments/results/EXP-001/exp001-results.json`

The JSON artifact is the recorded output of the experiment runner. The numerical reconstruction in this report provides an independent, human-readable explanation of the reported scores.

## 9. Metric Definitions and Interpretation

The metrics below describe this particular experiment. They are not validated general-purpose measures of character intelligence, personality, or behavioral quality.

### 9.1. Consequence Influence Score (CIS)

The current implementation maps actions to severity levels:

| Action | Severity |
|---|---:|
| `cooperate` | 0 |
| `cautious` | 1 |
| `refuse` | 2 |

For each character, the metric calculates the positive increase in action severity between the control and experimental conditions, divides that increase by the maximum possible severity difference, and averages the resulting values.

For this experiment:

- B: `(2 - 0) / 2 = 1.0`;
- C: `(1 - 0) / 2 = 0.5`;
- CIS: `(1.0 + 0.5) / 2 = 0.75`.

CIS therefore equals `0.75`.

**Interpretation:** the retrieved evidence caused a measurable movement toward a more cautious or refusing action in both evaluated characters.

**Limitation:** the current metric counts positive increases but does not penalize decreases in action severity. This must be considered when comparing future experiments.

### 9.2. Decision Consistency (DC)

DC measures whether pairwise action-severity ordering follows pairwise evidence-score ordering among experimental decisions.

With two evaluated characters, only one pair is available for comparison.

B has both:

- a higher evidence score than C;
- a more severe decision than C.

The ordering agrees, so:

`DC = 1.00`

**Interpretation:** in this scenario, the ordering of decisions follows the ordering of evidence scores.

**Limitation:** this is a scenario-level descriptive statistic based on one pair. It is not a general measure of character consistency, personality stability, rationality, or decision quality.

### 9.3. Decision Shift Rate

Decision Shift Rate is the proportion of evaluated characters whose action differs between the control and experimental conditions.

Both B and C changed their decisions:

\[
\frac{2}{2} = 1.00
\]

Therefore:

`Decision Shift Rate = 1.00`

**Interpretation:** both evaluated decisions changed when the retrieved evidence score was introduced.

## 10. Findings

### 10.1. Directly Supported by This Run

The completed run demonstrates that:

1. The objective world event was stored.
2. The event hash chain was verified successfully.
3. Three separate character-specific perception records were stored for the same event.
4. B and C retrieved their own relevant records at a timestamp 30 days after the event.
5. The retrieved records produced different evidence scores under the configured role and source weights.
6. The deterministic decision policy produced different actions for B and C.
7. Both experimental decisions differed from the no-evidence control decisions.

### 10.2. Interpretation

The run demonstrates an operational memory-to-decision pathway in the current prototype.

It also demonstrates that one shared objective event can be represented through distinct individual perception records and can produce differentiated downstream decision inputs.

The result supports the feasibility of this particular mechanism under the tested conditions.

It does not establish that the same behavior will generalize to other event types, larger populations, complex social situations, or LLM-driven decision systems.

## 11. Important Limitations

The results must be interpreted within the following limitations.

1. **Single deterministic scenario.** Only one betrayal event and two downstream decisions were evaluated.

2. **No LLM reasoning.** The decision engine is a transparent threshold-based policy, not a complete character cognition or reasoning system.

3. **Evidence-only decision input.** The current action is determined by evidence-score thresholds. Character identity, goals, personality, competing motives, and broader relationship history are not yet integrated into this decision.

4. **Control construction.** The control condition supplies zero evidence directly to the decision engine. It is not a second full simulation with the memory subsystem physically disabled.

5. **Simulated time interval.** The 30-day interval is represented by timestamps. The EXP-001 runner uses the default in-memory SQLite database. This run therefore does not demonstrate 30 days of continuous runtime or persistence across a process restart.

6. **Persistence tested separately.** Other automated tests exercise SQLite reopening for event and memory records. Those tests are separate from the EXP-001 run and should not be confused with evidence of long-term runtime persistence in this experiment.

7. **Retrieval aggregation.** The runner uses the maximum score among relevant retrieved traces. It does not yet model evidence accumulation, contradiction resolution, forgetting thresholds, or belief revision.

8. **Small metric sample.** DC is based on one pair of characters. Its value must not be generalized beyond this scenario.

9. **Prototype coefficients.** Role, source, context, and temporal-decay parameters are initial engineering choices. Their sensitivity and suitability require further testing.

10. **Limited behavioral interpretation.** A change in the threshold-based action demonstrates that the evidence score affects the current decision policy. It does not independently establish that a character has developed a persistent belief, emotion, intention, or relationship state.

These limitations define the boundaries of the current result and guide the next research steps.

## 12. Code Components Involved

The experiment uses the following components:

| Component | Responsibility |
|---|---|
| `src/vita_nps11/domain/events.py` | Objective world events and participant roles |
| `src/vita_nps11/domain/perception.py` | Character-specific perception records |
| `src/vita_nps11/storage/sqlite_store.py` | Event and memory-trace persistence; event hash-chain verification |
| `src/vita_nps11/memory/scoring.py` | Role, source, context weighting, and temporal decay |
| `src/vita_nps11/memory/engine.py` | Memory ingestion and retrieval |
| `src/vita_nps11/experiments/scenarios.py` | Deterministic betrayal scenario |
| `src/vita_nps11/experiments/decision_baseline.py` | Threshold-based decision instrument |
| `src/vita_nps11/experiments/metrics.py` | CIS, DC, and Decision Shift Rate |
| `src/vita_nps11/experiments/run_exp001.py` | Experiment orchestration and JSON output |

The experiment is intentionally built on the existing event, perception, storage, and memory components rather than implementing parallel versions of those mechanisms.

## 13. Follow-Up Research Questions

The next experiments should evaluate the behavior and limitations of existing mechanisms before introducing unnecessary new subsystems.

Priority questions:

1. Does the implemented temporal half-life curve behave as expected across multiple time intervals?
2. How sensitive are decisions to the selected half-life and role/source coefficients?
3. Do role weights remain distinguishable when other factors are held constant?
4. How should multiple supporting, conflicting, or unreliable memory traces be combined?
5. How should testimony and rumor alter individual beliefs without being treated as objective world truth?
6. How should identity, goals, relationships, and competing motivations interact with retrieved memory?
7. Does memory retrieval remain stable when the same character's records are stored, loaded, and retrieved after a process restart?

These questions provide a basis for subsequent controlled experiments. They do not imply that the corresponding mechanisms have already been implemented.

## 14. Conclusion

VITA-EXP-001 completed successfully as an initial deterministic validation of the memory-to-decision pathway.

The result supports a narrow conclusion:

**In the implemented scenario, character-specific memory traces retrieved after a simulated 30-day interval produced different evidence scores and different subsequent deterministic decisions compared with a zero-evidence control input.**

The experiment also confirms that the current prototype can preserve separate perception records associated with one objective world event and retrieve those records for individual characters.

The result does not establish general NPC autonomy, human-like cognition, psychological validity, or the effectiveness of the complete VITA-NPS11 architecture at scale.

Those remain open research questions.

---

**Record status:** Completed initial deterministic validation; machine-readable results preserved.

**Next technical step:** Review and test the existing memory-scoring and retrieval mechanisms before designing EXP-002.
