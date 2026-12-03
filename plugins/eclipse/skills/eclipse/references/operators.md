# ECLIPSE operators: full checklists

The six mechanisms are operations on a shared problem object. They are
not personas or agents talking to each other. Each one changes specific
fields of the JSON (see `schema.md`).

---

## M1: existence model

Goal: a *falsifiable* model of why the problem exists. This is not a
brainstorm.

1. Restate the user's input as a **phenomenon**: what is observed, by
   whom, when. "The machine uses too much energy", not "make the
   machine efficient".
2. `observations`: separate what is **measured**, **reported** (someone
   says so) and **assumed**. Most problems turn out to rest on reported
   or assumed observations.
3. `measurable_effect`: what number would change if the problem went
   away? If none exists, that is itself a finding: record it.
4. `causal_hypotheses`: at least two, and they must compete (if H1 is
   true, H2 is less likely). Include at least one that blames the goal
   or the framing itself ("the target is wrong").
5. `assumptions`: list what is silently taken for granted. Use these
   lenses (each tends to surface a different kind):
   - *Same operation*: the system must keep doing the same thing.
   - *Same means*: the same machine, device, channel, team or tool.
   - *Same source*: the energy, data, material or money comes from where it does today.
   - *Same place, same time*: it must happen here and now, continuously.
   - *Same owner*: this component or party must solve it.
   - *Same goal*: the stated goal is what is actually wanted.
   - *Noise*: what is treated as disturbance but might carry information?
   - *Measurement*: which "physical limit" is really a limit of how we measure?
   - *Time scale*: does the system behave differently on a much shorter or longer time scale?
   - *Instability*: is there a natural instability we fight that could be used instead?
   Tag `kind` (physical, technical, economic, organizational, human, goal).
6. `constraints`: **hard** (physics, law, safety), **soft** (cost,
   preference), **assumed** (nobody checked). Be strict: most "hard"
   constraints are soft or assumed.
7. `conventional_solutions`: write down what a competent, conventional
   assistant would answer right now. This list is what you are trying
   to beat, and it is banned as the first solution category. Then take
   the cheapest of them that might be good enough and add it to
   `candidates` with `conventional: true`, its rung and its effort. That
   is the **baseline**: every later candidate has to beat it on value
   for effort.
8. `statement`: one sentence, the current formulation. It is allowed to
   be wrong. It will change.
9. Ask the user 2–4 questions aimed at the assumptions that carry the
   most weight, the ones whose falsity would change everything. Update
   `verified` from their answers. One question should be whether the
   baseline would be good enough. If the answer is yes, say so and stop:
   ECLIPSE is the wrong tool for that problem.

---

## M2: mutation

Apply every operator to the *conditions* of the problem. Record each as
`{operator, world, breaks: [A-ids], question}`.

| Operator | Guiding question |
|---|---|
| inversion | What if what we call the problem is actually a necessary function, or a resource? |
| elimination | What if the function that creates the problem is removed entirely? What is it for? |
| substitution | What if the underlying process is replaced by a different physical, informational or organizational mechanism? |
| relocation | Can the problem be moved to a place or a *time* where it is much cheaper or invisible? |
| amplification | What if we deliberately make it worse until its mechanism becomes visible? |
| decomposition | Can it be split so the parts no longer have to be solved together? Which single component does several jobs at once? |

Rules:
- A world states changed conditions, not a fix. "The mic is not the
  speech detector" is a world. "Use a better mic" is a fix.
- `breaks` must cite real assumption IDs. No breaks means it is a
  reworded solution, so drop it.
- Produce all six, even when one looks silly. The silly ones feed M3.
- Elimination and relocation are where the lowest rungs of the
  simplicity ladder usually come from. Give them real effort.

---

## M3: collision

Take two (or three) worlds that are each coherent but contradict each
other, and look for a construction where both are true.

Separation patterns for finding the construction (from TRIZ's
separation principles, generalized):

- **In time**: A holds at some moments and B at others. Can the switch
  happen when it costs nothing?
- **In space**: A holds here and B holds there.
- **On condition**: A holds when X and B holds when not-X. Is X
  predictable in advance?
- **In scale**: A holds for the whole while B holds for the parts, or
  the reverse.
- **In function**: one component does two jobs. Give each job to a
  different component.

A useful related tool is the evaporating cloud from Goldratt's thinking
processes. Write "To get <goal> we need <A>, and to get <goal> we need
<B>; A and B conflict because <assumption>". Then attack the assumption.

Record each as `{worlds, conflict, construction, question, spawned}`.
When a construction proposes a change in reality, also add it to
`candidates` on the problem it addresses (the offspring, if one is
spawned), with its rung and effort. Look for constructions from the
bottom of the simplicity ladder up (see below).
Spawn an offspring problem only when the question is a genuinely
different problem, not a sub-task of the parent:

```
SCRIPT --garden D new --parent P-001 --origin "collision:<short>" \
  --title "..." --phenomenon "..."
```

Then give the offspring a minimal M1 model: at least two hypotheses,
its key assumptions, its conventional solutions.

---

## M4: reality intervention

An experiment exists to **change your understanding**, not to show that
a favourite idea works. This is Platt's *strong inference*: design the
crucial experiment that rules out one of the competing hypotheses.

For each experiment:

- `question`: what we will know afterwards that we don't know now.
- `discriminates`: at least two hypothesis IDs.
- `predictions`: what each hypothesis predicts we will see. If they
  predict the same thing, the experiment is worthless. Redesign it.
- `kind`: calculation, simulation, measurement, prototype, observation
  (of another system that already lives in the changed world),
  organizational (change a routine for a week), desk-research.
- `cost`: in hours and money, honestly.
- Prefer, in order: whatever is runnable this session (calculation,
  simulation, desk research), then whatever takes under a day, then
  everything else.
- If the baseline might be good enough and checking that is cheap,
  check it before working on a candidate that costs more. Often an
  experiment already planned can answer it at no extra cost: add the
  question to that experiment.

Observation of another system is underrated. Some other field almost
always already lives in your mutated world. Find it and look at it.

---

## M5: collapse

After results come in, record them faithfully on the experiment, update
`causal_hypotheses[].status` (supported / refuted / open), mark newly
verified assumptions, then set `collapse`:

| Verdict | Meaning | Action |
|---|---|---|
| smaller | Same problem, less of it | Keep active; rescore |
| moved | It reappeared elsewhere | New object for the new location; this one is `dormant` or `solved` |
| gone | It no longer exists | Status `eliminated`. This is the goal of the process |
| different | It turned out to be another problem | New object; this one `abandoned` |
| misframed | The definition was wrong | `abandoned`, with the reason; new object with the corrected framing |
| opportunity | The experiment revealed something worth more | Seed it (M6); this one keeps its status |
| unchanged | Nothing moved | Is the experiment or the model wrong? Revisit M1 assumptions |

Abandoning is not failure. A garden where nothing is ever abandoned is
not learning.

Update `candidates` too. A candidate shown insufficient keeps its entry,
with `good_enough: false` and a `note`. If the baseline turns out good
enough, the problem is `solved`. Say so plainly: the cheap answer
winning is a result, not a failure.

---

## M6: seeding

Go through every `anomalies` entry and every refuted hypothesis. For
each, ask: *why did this happen, and could it be used?* If the answer
points somewhere new, create an offspring with
`--origin "seed:P-xxx/Ey"`. The population grows through surprises, not
through brainstorming. A surprise that points to a one-line fix is a
candidate on the existing problem, not a seed.

---

## The simplicity ladder

Among the changes that would make a problem go away, prefer the
cheapest and simplest. Look from the bottom rung up, stop at the first
one that would plausibly work, and record what you find on the way as
`candidates`.

| Rung | Ask |
|---|---|
| `remove` | What can be deleted (a step, a component, a requirement, the function itself) so that the problem cannot arise? |
| `reconfigure` | Which setting, threshold, order, timing or placement of what already exists would do it? Which habit? |
| `reuse` | What already present could do the job: elsewhere in the system, in the users' hands, or in a neighbouring system? |
| `add` | What is the smallest new part that would do it? |
| `build` | Only now: what new subsystem, device, service or organisation? |

A candidate:

```json
{"text": "Carry the phone high and outside the body", "rung": "reconfigure",
 "effort": 0, "conventional": false, "good_enough": null,
 "source": "M1 question to the owner"}
```

- `effort` is 0–5 on the E rubric in `scoring.md`. Rung and effort
  usually agree, but not always: a reconfiguration across a whole fleet
  can cost more than a small part.
- `good_enough`: `null` until an experiment says otherwise, then `true`
  or `false`. Keep insufficient candidates; they record what was tried.
- `add` and `build` need `why_not_lower`: one sentence on why removing,
  reconfiguring or reusing would not do. Writing it is often how a
  lower rung turns up.
- A candidate is a hypothesis about reality, not an answer. Rule R1
  still holds for conventional ones.

---

## Worked micro-example (from the original conversation)

Phenomenon: too much water disappears from farmland.

- Conventional (banned first): better irrigation, mulching, drip
  irrigation, water-retaining materials, soil-moisture sensing.
- Baseline: mulching with the farm's own crop residue (reuse, effort 1).
  Whatever the process finds has to beat that on value for effort.
- Mutations: Why must water be stored in the soil? (elimination). Is
  loss a symptom of wrong transport? (inversion). Can the plant's need
  be met without keeping the surrounding soil moist? (decomposition).
- Collision: "water must be available in the soil" × "water need not be
  stored in the soil if it can arrive another way" → can a plant's
  water access be regulated without controlling the whole root zone's
  water balance?
- Seed: a distributed system where the plant's *local* need, not the
  soil's average moisture, is the regulated variable.

None of this is a known breakthrough. It is a different research track,
born from mutating the problem, with no destination fixed in advance.
It sits on the `build` rung, so its `why_not_lower` has to say why
mulching and a changed watering schedule would not be enough.
