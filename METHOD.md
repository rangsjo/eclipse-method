# ECLIPSE method specification

**Existence-driven Computational Problem Elimination**
Version 0.1.0 · Status: experimental

This document defines the method. `plugins/eclipse/skills/eclipse/` is
one implementation of it: a Claude skill plus a reference tool,
`garden.py`. The key words MUST, MUST NOT, SHOULD and MAY are used as in
RFC 2119.

---

## 1. Purpose

Most problem-solving processes, human or AI, take a problem statement
and search for a solution. Every improvement then stays bound to the
initial statement. ECLIPSE inverts this:

> The process searches for changes in understanding, or in reality, that
> make the problem stop existing. Its output is not a solution. It is a
> changed understanding of what needs to be solved at all, plus the next
> experiment that would change that understanding further.

ECLIPSE treats problems as objects that are modelled, mutated, collided,
tested against reality, collapsed and reproduced. Over time a **garden**
holds a **population** of problems, ranked by how much they are worth
pursuing.

### 1.1 Scope

ECLIPSE is intended for problems where:

- conventional fixes are known and insufficient;
- two requirements seem to conflict and the trade-off is treated as unavoidable;
- the framing itself is suspected to be wrong;
- cheap experiments are possible, and the horizon is days to weeks.

ECLIPSE is NOT intended for well-specified tasks, lookups, problems
that can never be tested, or questions that need an answer within the
hour. An implementation SHOULD say so and help directly instead.

---

## 2. Terms

| Term | Definition |
|---|---|
| **Phenomenon** | What is observed, by whom, when. Not a wish or a solution ("the machine uses too much energy", not "make it efficient"). |
| **Problem object** | The unit of the method: a structured, versioned record of one problem formulation (§6, schema in `problem.schema.json`). Identified `P-NNN`. |
| **Existence model** | The part of a problem object that states what must be true for the problem to exist: observations, hypotheses, assumptions, constraints. |
| **Conventional solutions** | What a competent, conventional problem-solver would propose immediately. Recorded as a baseline and banned as the first solution category (§8, R1). |
| **World** | A coherent alternative set of problem conditions, produced by applying an operator (§4.2) to the existence model. |
| **Collision** | A pairing of worlds that contradict each other, together with a search for a construction in which both hold (§4.3). |
| **Experiment** | An intervention designed to discriminate between competing hypotheses (§4.4). |
| **Reality gate** | The point where the process stops and waits for an experiment to be run in reality (§9). |
| **Verdict** | The classification of a problem after evidence arrives (§4.5). |
| **Offspring** | A problem object created from another one, by collision or by seeding. Its `parent` names the source. |
| **Seed** | An offspring created from an anomaly or a failed experiment (§4.6). |
| **Garden** | The persistent store of a population of problem objects (§7). |
| **Epistemic friction** | The rule set that rewards changing understanding rather than producing plausible ideas (§8). |

---

## 3. The loop

```mermaid
flowchart TD
    A[Phenomenon] --> M1[M1 Existence model]
    M1 --> M2[M2 Mutation]
    M2 --> M3[M3 Collision]
    M3 -->|offspring| POP[(Population)]
    M3 --> M4[M4 Reality intervention]
    POP --> SEL[Select]
    SEL --> M4
    M4 --> GATE{{Reality gate}}
    GATE --> M5[M5 Collapse]
    M5 -->|anomalies| M6[M6 Seeding]
    M6 -->|offspring| POP
    M5 -->|rescore| POP
```

A **cycle** is one pass from an entry point to the reality gate. Entry
points:

| Situation | Entry |
|---|---|
| New phenomenon | M1 → M2 → M3 → M4, stop at the gate |
| Results arrive | M5 → M6 → Select → M4, stop at the gate |
| "What next?" | Select → M4, stop at the gate |

---

## 4. Mechanisms

Each mechanism is an operation on problem objects, not a persona or an
agent. Each lists the fields it writes.

### 4.1 M1: Existence model

- **Input:** a phenomenon.
- **Writes:** `phenomenon`, `statement`, `observations`,
  `measurable_effect`, `causal_hypotheses`, `assumptions`,
  `constraints`, `conventional_solutions`.
- **Requirements:**
  - Each observation MUST be tagged `measured`, `reported` or `assumed`.
  - There MUST be at least two competing causal hypotheses, and there
    SHOULD be one that blames the goal or the framing itself.
  - Each hypothesis MUST state a falsifier: the observation that would
    refute it.
  - Each assumption starts `verified: false`.
  - Each constraint MUST be typed `hard`, `soft` or `assumed`.
  - `conventional_solutions` MUST be non-empty.
- **Exit:** the implementation asks the problem owner 2–4 questions
  aimed at the assumptions that carry the most weight, and records the
  answers (`verified`, `holds`, `note`).

### 4.2 M2: Mutation

- **Input:** an existence model.
- **Writes:** `transformations[]`.
- **Operators.** Each operator applies to the *conditions* of the
  problem, not to solutions:

| Operator | Question it asks |
|---|---|
| `inversion` | What if what we call the problem is a necessary function, or a resource? |
| `elimination` | What if the function that creates the problem is removed entirely? |
| `substitution` | What if the underlying mechanism is replaced by a different physical, informational or organisational one? |
| `relocation` | Can the problem be moved to a place or *time* where it is much cheaper or invisible? |
| `amplification` | What if it is made deliberately worse until its mechanism becomes visible? |
| `decomposition` | Can it be split so the parts no longer have to be solved together? Which single component does several jobs at once? |

- **Requirements:** every operator SHOULD be applied at least once. Each
  transformation MUST name the assumption IDs it breaks (`breaks`) and
  end in a question. A transformation that breaks no assumption is a
  reworded solution and SHOULD be dropped.

### 4.3 M3: Collision

- **Input:** two or more worlds that are each coherent but contradict each other.
- **Writes:** `collisions[]`; MAY create offspring.
- **Operation:** search for a construction in which both worlds hold,
  using these separation patterns:
  - **time**: A holds at some moments, B at others;
  - **space**: A holds here, B there;
  - **condition**: A holds when X, B when not-X;
  - **scale**: A for the whole, B for the parts;
  - **function**: one component does two jobs, so give each job to a different component.
- **Requirements:** an offspring MUST be created only when the resulting
  question is a different problem, not a sub-task of the parent. Its
  origin is `collision:<short label>`, and it MUST receive at least a
  minimal M1 model. A collision without a convincing construction is
  recorded with `spawned: null`.

### 4.4 M4: Reality intervention

- **Input:** the top-ranked active problems.
- **Writes:** `experiments[]`.
- **Requirements:**
  - Each experiment MUST list at least two hypothesis IDs it
    discriminates between, and MUST give a prediction for each of them.
    If every hypothesis predicts the same outcome, the experiment is
    worthless.
  - Predictions MUST be recorded before the experiment is executed.
  - `kind` is one of `calculation`, `simulation`, `measurement`,
    `prototype`, `observation` (of another system already living in the
    mutated world), `organizational`, `desk-research`.
  - `cost` MUST be stated honestly.
  - The cheapest experiment with the highest information value SHOULD
    be preferred.
- **Experiment lifecycle:** `planned` → `running` → `done` | `dropped`.
  A `done` experiment MUST have a `result`. A `dropped` experiment keeps
  `result: null` and SHOULD carry a `note` saying why.

### 4.5 M5: Collapse

- **Input:** experiment results.
- **Writes:** the experiment's `result` and `anomalies`, the
  hypotheses' `status`, the assumptions' `verified`/`holds`, the
  problem's `collapse` and `status`.
- **Verdicts:**

| Verdict | Meaning | Required action |
|---|---|---|
| `smaller` | Same problem, less of it | Rescore; keep active or set dormant |
| `moved` | It reappeared elsewhere | New object for the new location; this one `dormant` or `solved` |
| `gone` | The problem no longer exists | Status `eliminated`. This is the goal of the method |
| `different` | It turned out to be another problem | New object; this one `abandoned` |
| `misframed` | The definition was wrong | This one `abandoned`; new object with the corrected framing |
| `opportunity` | Something more valuable was revealed | Seed it (M6) |
| `unchanged` | Nothing moved | Revisit the M1 assumptions; suspect the experiment |

- **Requirement:** a dead framing MUST NOT be patched in place. When
  the definition is wrong, the object is abandoned and a new one is
  created.

### 4.6 M6: Seeding

- **Input:** anomalies and refuted hypotheses.
- **Writes:** new problem objects with origin `seed:P-NNN/E<n>`.
- **Operation:** for each anomaly, ask *why did this happen, and can it
  be used?* Create an offspring only when the answer points somewhere
  new. Not every anomaly is a problem. A one-line fix SHOULD be recorded
  as such and not seeded.

### 4.7 Select

- **Writes:** `scores`, `score_notes`, and `status` of the problems not chosen.
- Each active problem is scored 0–5 on:

| | Meaning |
|---|---|
| **V** | practical value if the problem is dissolved |
| **I** | information value of its *next planned* experiment (≤ 1 if none is planned) |
| **D** | distance from established problem formulations |
| **F** | falsifiability |
| **C** | cost to test (subtracted) |

- **Selection function:** `S(P) = α·V + β·I + γ·D + δ·F − λ·C`, with
  weights stored in the garden (default 1.0 each). Ties go to the lower
  C. The rubric is in `references/scoring.md`.
- Problems not chosen SHOULD become `dormant`, not deleted.

---

## 5. Problem lifecycle

```
            ┌──────── dormant ◄───────┐
            ▼                         │
created → active ──► eliminated   (verdict gone)
            │   ──► abandoned    (verdict misframed / different)
            │   ──► solved       (solved conventionally, or moved away)
            └─────────────────────────┘
```

Every status change MUST be recorded in the object's `history`, with a
reason.

---

## 6. The problem object

The normative schema is
[`plugins/eclipse/skills/eclipse/references/problem.schema.json`](plugins/eclipse/skills/eclipse/references/problem.schema.json)
(JSON Schema 2020-12). A human-readable version is in
`references/schema.md`. Element IDs are local to a problem: `O<n>`
observations, `H<n>` hypotheses, `A<n>` assumptions, `C<n>`
constraints, `E<n>` experiments. A global reference is written
`P-NNN/E<n>`.

---

## 7. The garden

A garden is a directory:

```
<garden>/
  garden.json          title, description, created, weights   (garden.schema.json)
  problems/P-NNN.json  one problem object per file
  log.md               append-only chronological log
  population.md        generated view: ranking, lineage, reality gate
  experiments/         code for calculations and simulations, assumptions in docstrings
```

A garden SHOULD be kept under version control, which provides the
history the method requires.

---

## 8. Epistemic friction (normative rules)

An implementation MUST NOT reward an idea for being elegant,
reasonable or well phrased. It rewards discovering unverified
assumptions, designing discriminating experiments, discovering that a
formulation is wrong, breaking several design premises at once, large
change from few interventions, and revealing problems worth more than
the original.

| Rule | Requirement |
|---|---|
| **R1 Banned first category** | Nothing in `conventional_solutions` may be presented as the answer. It MAY return later only when an experiment justifies it, and the justification MUST be recorded. |
| **R2 Name the broken assumption** | Every mutation, collision and candidate idea MUST cite the assumption IDs it breaks. |
| **R3 Mechanism, not application** | For any idea, state the "known technique applied to a known domain" version of it and what differs at the level of mechanism (`mechanism_note`). If nothing differs, say so. |
| **R4 Falsifier** | Every hypothesis and idea MUST state the observation that would refute it. |
| **R5 Honest novelty** | No claim of novelty. Prior art is checked when possible and recorded as found, not found, or "from memory". |
| **R6 Terse over eloquent** | Entries are short. |

---

## 9. The reality gate (normative)

- An implementation MUST NOT invent an experiment result, and MUST NOT
  write a predicted outcome into a `result` field.
- Experiments of kind `calculation`, `simulation` and `desk-research`
  MAY be executed by the implementation itself. The code is saved in
  `experiments/`, the stated assumptions travel with the result, and
  primary sources are preferred and cited.
- All other kinds wait for the problem owner. Ending a cycle at the
  gate, with experiments queued, is the method working as intended.

---

## 10. Conformance

A garden conforms when:

1. every `problems/*.json` validates against `problem.schema.json`, and
   `garden.json` against `garden.schema.json`;
2. the referential rules below hold (checked by `garden.py validate`).

**Errors** (non-conforming):
- `parent` does not exist, or the parent does not list the child in `offspring`
- an `offspring` entry or a collision's `spawned` does not exist
- a transformation cites an unknown assumption, or uses an unknown operator
- an experiment discriminates an unknown hypothesis, or lacks a prediction for one it discriminates
- a `done` experiment without a result, or a planned or running experiment with one
- an assumption with `holds` that is not `verified`
- a score outside 0–5
- duplicate element IDs within a problem

**Warnings** (conforming, but suspect):
- an active problem with fewer than two hypotheses, or with empty `conventional_solutions`
- a transformation that breaks no assumption
- an experiment discriminating fewer than two hypotheses
- an active problem that is not fully scored
- an abandoned or eliminated problem without a collapse verdict

An implementation conforms when it produces conforming gardens and
follows §8 and §9.

---

## 11. Relation to prior work

The parts are not new, and the method does not claim they are:

| Part | Closest prior work |
|---|---|
| M1 | Assumption mapping; root-cause analysis |
| M2 | SCAMPER (Eliminate, Reverse, Substitute); TRIZ |
| M3 | TRIZ separation principles; Goldratt's evaporating cloud |
| M4 | Platt's *strong inference* (1964); Bayesian experimental design |
| M5/M6 | Abductive reasoning; serendipity capture |
| Population, Select | Evolutionary search; portfolio management |

What ECLIPSE specifies is the combination:

- a persistent, versioned problem object with lineage;
- evolved by explicit operators;
- selected by information value rather than by how good an idea sounds;
- with a hard boundary between what the AI may compute and what reality must answer.

Whether the combination outperforms plain AI-assisted problem solving
is an open empirical question. A fair test is to run the same problem
both ways and compare where each ends up.

---

## 12. Versioning

The method, the schema and the reference tool share one version
number. Changes to required fields or normative rules bump the minor
version while below 1.0.
