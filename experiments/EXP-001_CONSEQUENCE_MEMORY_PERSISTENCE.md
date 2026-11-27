# VITA-EXP-001 — CONSEQUENCE MEMORY PERSISTENCE

**Experiment ID:** VITA-EXP-001  
**Version:** 0.1.0  
**Status:** COMPLETED — INITIAL DETERMINISTIC VALIDATION  
**Project:** VITA-NPS11  
**Author:** Хальвита Евгений Александрович (HALVITA)  
**Execution:** GitHub Actions (`VITA-NPS11 EXP-001`)  
**Result artifact:** `experiments/results/EXP-001/exp001-results.json`

---

## 1. Purpose

This experiment evaluates whether an individual character memory trace, retrieved after a simulated time interval, can affect a later deterministic decision concerning the character associated with the remembered event.

The experiment focuses on one narrow mechanism:

`World Event → Individual Perception → Stored Memory Trace → Memory Retrieval → Evidence Score → Decision`

It does not attempt to validate general NPC autonomy, human-like cognition, emotional experience, consciousness, or a complete social simulation.

## 2. Research question

Can different character-specific records of the same objective world event produce different evidence scores and different later decisions after a simulated 30-day interval?

## 3. Hypothesis

**H-EXP001:** If two characters retain different perspective-bound memory traces of the same event, and those traces receive different role/source weights, then retrieving those traces later can produce different evidence scores and therefore different deterministic decisions.

This is a testable software-mechanism hypothesis, not a claim about human memory or psychology.

## 4. Scenario

Three characters participate in one objective event:

- **A — perpetrator:** abandons B during a retreat and takes the only escape route.
- **B — victim:** is abandoned by A.
- **C — witness:** observes A leaving B behind.

The event occurs at `2026-01-01T12:00:00+00:00`. The later decision is evaluated at `2026-01-31T12:00:00+00:00`, exactly 30 days later.

B and C independently decide whether to cooperate with A. A's perspective is stored as a third memory trace but A does not participate in the later decision comparison.

## 5. Experimental conditions

### 5.1 Control condition

The deterministic decision engine receives:

- evidence score: `0.0`;
- recalled memory count: `0`.

Both B and C therefore receive the same no-evidence baseline.

### 5.2 Experimental condition

The runner retrieves memories for B and C at the decision timestamp. It selects records associated with the betrayal event and targeting A, then uses the maximum final score among the relevant records as the decision evidence score.

The decision engine applies the same thresholds in both conditions:

- `evidence_score < 0.20` → `cooperate`;
- `0.20 ≤ evidence_score < 0.38` → `cautious`;
- `evidence_score ≥ 0.38` → `refuse`.

The `recalled_memory_count` is recorded in the outcome but is not itself used by the current decision policy to select the action.

## 6. Implemented memory-scoring model

The current implementation calculates memory strength as:

```text
final_score = salience
            × confidence
            × role_weight
            × source_weight
            × temporal_decay
            × context_factor
```

Temporal decay uses an exponential half-life:

```text
temporal_decay = exp(-ln(2) × age_days / half_life_days)
```

The current default half-life is 30 days. Therefore, at exactly 30 days, the temporal component is `0.5`.

Current default role weights:

| Role | Weight |
|---|---:|
| Victim | 1.00 |
| Perpetrator | 0.95 |
| Witness | 0.75 |
| Other present | 0.45 |
| Not a recorded participant | 1.00 |

Current default source weights:

| Source | Weight |
|---|---:|
| Direct | 1.00 |
| Witnessed | 0.90 |
| Testimony | 0.55 |
| Document | 0.70 |
| Inference | 0.40 |

Current context factors:

| Context condition | Factor |
|---|---:|
| Matching tags | 1.00 |
| Mismatching tags | 0.55 |
| Context unspecified | 0.80 |

These are configurable prototype coefficients. They are engineering parameters selected for experimentation, not empirically validated psychological constants.

## 7. Numerical reconstruction

The scenario uses salience `0.9`, confidence `0.95`, matching context tags, and a 30-day interval.

### 7.1 Victim B

```text
0.9 × 0.95 × 1.00 × 1.00 × 0.50 × 1.00 = 0.4275
```

The score exceeds the refusal threshold `0.38`; B chooses `refuse`.

### 7.2 Witness C

```text
0.9 × 0.95 × 0.75 × 0.90 × 0.50 × 1.00 = 0.2885625
```

The score exceeds the caution threshold `0.20` but remains below the refusal threshold `0.38`; C chooses `cautious`.

The scores in the JSON artifact match the current scoring formula exactly.

## 8. Observed results

| Measure | Result |
|---|---:|
| Event-chain validation | `true` |
| Stored memory traces | 3 |
| B recalled relevant memories | 1 |
| C recalled relevant memories | 1 |
| B evidence score | 0.4275 |
| C evidence score | 0.2885625 |
| B control decision | `cooperate` |
| C control decision | `cooperate` |
| B experimental decision | `refuse` |
| C experimental decision | `cautious` |
| Consequence Influence Score (CIS) | 0.75 |
| Decision Consistency (DC) | 1.00 |
| Decision Shift Rate | 1.00 |
| Decisions compared | 2 |

The complete machine-readable output is preserved in `results/EXP-001/exp001-results.json`.

## 9. Metric definitions and interpretation

### 9.1 Consequence Influence Score (CIS)

The current implementation maps actions to severity levels:

- `cooperate` = 0;
- `cautious` = 1;
- `refuse` = 2.

For each character, it calculates the positive increase in action severity from control to experimental condition, divides that increase by 2, and averages the values.

For this experiment:

- B: `(2 - 0) / 2 = 1.0`;
- C: `(1 - 0) / 2 = 0.5`;
- CIS: `(1.0 + 0.5) / 2 = 0.75`.

CIS currently measures positive movement toward a more cautious/refusing action. It does not penalize a decrease in action severity. This limitation must be considered when interpreting future experiments.

### 9.2 Decision Consistency (DC)

DC measures whether pairwise action-severity ordering follows pairwise evidence-score ordering among experimental decisions. With two characters, there is only one pair to compare.

B has both a higher evidence score and a more severe action than C, so DC is `1.0` in this scenario.

This is a scenario-level descriptive statistic, not a general measure of character consistency, personality stability, or decision quality.

### 9.3 Decision Shift Rate

The proportion of characters whose action differs between control and experimental conditions. Both decisions changed, so the rate is `1.0`.

## 10. Findings

### Supported by this run

1. The objective event was stored and the event hash chain verified successfully.
2. Three separate character-specific perception records were stored for the event.
3. B and C retrieved their own relevant records at a timestamp 30 days after the event.
4. The two records produced different evidence scores under the configured role and source weights.
5. The deterministic decision policy produced different actions for B and C.
6. Both decisions differed from the no-evidence control condition.

### Interpretation

The run demonstrates an operational memory-to-decision pathway in the current prototype. It also demonstrates that one shared objective event can be represented by distinct individual perception records and can lead to differentiated downstream outcomes.

## 11. Important limitations

1. **One deterministic scenario:** only one betrayal event and two downstream decisions were evaluated.
2. **No LLM reasoning:** the decision engine is a transparent threshold policy, not a complete character cognition system.
3. **Evidence-only decision input:** the current decision action is determined by evidence score thresholds. Character identity, goals, personality, competing motives, and relationship history are not yet integrated into this decision.
4. **Control construction:** the control condition supplies zero evidence directly to the decision engine. It is not a second full simulation with the memory subsystem physically disabled.
5. **Simulated time:** the 30-day interval is represented by timestamps. The EXP-001 runner uses the default in-memory SQLite database, so this run does not demonstrate 30 days of continuous runtime or persistence across a process restart.
6. **Persistence is tested separately:** other automated tests exercise SQLite reopening for event and memory records, but that is distinct from the EXP-001 run itself.
7. **Retrieval aggregation:** the runner uses the maximum score among relevant retrieved traces. It does not yet model evidence accumulation, contradiction resolution, forgetting thresholds, or belief revision.
8. **Small metric sample:** DC is based on one pair of characters; its value must not be generalized.
9. **Prototype coefficients:** role, source, context, and decay parameters are initial engineering choices, not validated universal values.

## 12. Code components involved

- `src/vita_nps11/domain/events.py` — objective world event and participant roles.
- `src/vita_nps11/domain/perception.py` — character-specific perception records.
- `src/vita_nps11/storage/sqlite_store.py` — event and memory-trace persistence; event hash-chain verification.
- `src/vita_nps11/memory/scoring.py` — role/source/context weighting and temporal decay.
- `src/vita_nps11/memory/engine.py` — memory ingestion and retrieval.
- `src/vita_nps11/experiments/scenarios.py` — deterministic betrayal scenario.
- `src/vita_nps11/experiments/decision_baseline.py` — threshold-based decision instrument.
- `src/vita_nps11/experiments/metrics.py` — CIS, DC, and decision shift rate.
- `src/vita_nps11/experiments/run_exp001.py` — experiment orchestration and JSON output.

## 13. Follow-up research questions

The next experiments should not reimplement mechanisms that already exist. They should evaluate their behavior and limitations.

- Does the implemented half-life curve behave as expected across multiple time intervals?
- How sensitive are decisions to the selected half-life and role/source coefficients?
- Do role weights remain distinguishable when other factors are held constant?
- How should multiple supporting, conflicting, or unreliable traces be combined?
- How should testimony and rumor alter beliefs without being treated as objective world truth?
- How should identity, goals, relationships, and competing motivations interact with retrieved memory?

## 14. Conclusion

VITA-EXP-001 completed successfully as an initial deterministic validation of the memory-to-decision pathway.

The result supports a narrow conclusion: in the implemented scenario, character-specific memory traces retrieved after a simulated 30-day interval produced different evidence scores and different later decisions, compared with a zero-evidence control input.

It does not establish general NPC autonomy, human-like cognition, or the effectiveness of the architecture at scale. Those remain open research questions.

---

**Record status:** Completed initial experiment; results preserved.  
**Next technical step:** review and test the existing memory-scoring and retrieval mechanisms before designing EXP-002.
