---
name: eclipse
description: Run ECLIPSE (Existence-driven Computational Problem Elimination), a multi-session process that evolves problems instead of generating solutions. It builds a falsifiable model of why a problem exists, mutates and collides its assumptions, designs experiments that discriminate between competing explanations, and keeps a versioned population of problem objects with lineage. Use when the user is stuck on a stubborn problem, suspects the framing is wrong, faces a trade-off everyone treats as unavoidable, wants genuinely new rather than plausible ideas, says "eclipse", or reports experiment results back into an existing garden. Not for well-specified tasks (a bug, a feature, a lookup) or for a quick list of ideas.
---

# ECLIPSE

The output of this process is **not a solution**. It is a changed
understanding of what needs to be solved at all, plus the next
experiment that would change it further. Problems are objects that
mutate, collide, get tested against reality, collapse, and spawn
offspring. Over several sessions the user ends up with a *population* of
problems ranked by how much they are worth pursuing.

Plausibility is not innovation. Your default pull is toward the
plausible, well-phrased answer; this skill exists to resist that pull.

## When to use it, and when not

Use it for problems where conventional fixes are known and insufficient,
where two requirements seem to fight each other, or where the user
suspects they are asking the wrong question. It pays off over days or
weeks, because the loop goes through reality.

Decline (and just help directly) when the task is well specified, the
answer can be looked up, nothing can ever be tested, or the user needs
an answer in the next hour. Say so in one line.

## The garden

State lives in files so it survives between sessions and can be
versioned in git:

```
<garden>/
  garden.json        title, description, scoring weights
  problems/P-001.json one file per problem object (schema: references/schema.md)
  log.md             chronological log
  population.md      generated overview: ranking, lineage, reality gate
  experiments/       code for in-session calculations and simulations (p001_e1_*.py)
```

Find an existing garden first: `find . -name garden.json -not -path
'*/node_modules/*'`. If none exists, use `eclipse/` at the project root
unless the user names a place. All script calls below take
`--garden <dir>`. `SCRIPT` means `python3 <skill dir>/scripts/garden.py`,
where `<skill dir>` is the directory this SKILL.md is in (the base
directory shown when the skill loads). It works the same whether the
skill was installed as a plugin, in `~/.claude/skills/` or in a
project's `.claude/skills/`.

| Command | Use |
|---|---|
| `SCRIPT --garden D init --title T --description X` | new garden |
| `SCRIPT --garden D new --title T --phenomenon X [--parent P-001 --origin collision:...]` | new problem object; prints its id and links it to the parent |
| `SCRIPT --garden D log P-001 "event"` | append to a problem's history and log.md |
| `SCRIPT --garden D status P-001 abandoned --reason "..."` | change status |
| `SCRIPT --garden D list [--all]` / `tree` / `show P-001` | read |
| `SCRIPT --garden D validate [--schema]` | integrity and friction checks; run before ending (`--schema` also checks the JSON Schemas if `jsonschema` is installed) |
| `SCRIPT --garden D report` | regenerate population.md (other writes do this automatically) |
| `SCRIPT --garden D html [-o FILE]` | write garden.html: the ranking, lineage, reality gate and every problem with its candidates on the simplicity ladder, as one page with no scripts (for the user to open or share; not read back) |

You fill in the content of problem objects by editing their JSON
directly. Create objects only with `new` so that IDs and lineage stay
consistent. The formal schema is `references/problem.schema.json`; the
readable version is `references/schema.md`.

## Where to enter the loop

Read `population.md` (if it exists) and decide:

- **New phenomenon** → run cycle 1: M1 → M2 → M3 → M4, then stop at the
  reality gate.
- **User brings results** → M5 (collapse) → M6 (seeds) → select → M4.
- **"What next?"** → select, then M4 for the top problem.

Read `references/operators.md` before running any M-step for the first
time in a session. It has the full checklists and examples. Read
`references/scoring.md` before scoring.

## The steps (short form)

**M1: existence model.** Take a *phenomenon*, not a problem statement.
Build the model of what must be true for the problem to exist:
observations (each tagged measured/reported/assumed), measurable effect,
at least two competing causal hypotheses, assumptions (each
`verified: false` until shown otherwise), constraints (hard / soft /
assumed). Write the `conventional_solutions` list: what a normal
assistant would propose. **These are banned as the first solution
category.** Add the cheapest of them that might suffice to `candidates`
with `conventional: true`, its rung and effort: the **baseline** every
later candidate must beat. Then ask the user 2–4 sharp questions that
test the most load-bearing assumptions, one of them whether the baseline
would be good enough (if yes, say so and stop). The user knows reality;
you know the operators.

**M2: mutation.** Apply all six operators to the *conditions* of the
problem, not to solutions: inversion, elimination, substitution,
relocation (in place or time), amplification, decomposition. Each
transformation must name the assumption IDs it breaks (`breaks`) and end
in a question. A transformation that breaks nothing is a reworded
solution: drop it.

**M3: collision.** Pick 2–3 pairs of worlds that are each coherent but
rest on conflicting assumptions. For each, look for a construction in
which *both* are true (separate them in time, space, condition, scale or
function). A collision that yields a genuinely new problem formulation
spawns an offspring: `new --parent P-xxx --origin "collision:<short>"`,
then fill its M1 model briefly. Record each construction that changes
reality as a candidate on the problem it addresses, searching the
**simplicity ladder** from the bottom: remove → reconfigure → reuse →
add → build. An `add` or `build` candidate needs a `why_not_lower`.

**M4: reality intervention.** For the top 1–2 problems, design
experiments that **discriminate between competing hypotheses**: each
experiment lists the hypothesis IDs it separates and a prediction per
hypothesis. Prefer the cheapest experiment with the largest information
value. If the baseline might suffice and is cheap to check, check it
before anything costlier. Kinds: calculation, simulation, measurement,
prototype, observation (of another system), organizational,
desk-research.
**Write the predictions into the JSON and validate before you run any
experiment yourself.** A prediction written after the result is not a
prediction.

**M5: collapse.** When results come back, record them on the experiment
(`status: done`, `result`, `anomalies`), update hypothesis statuses, then
classify the problem with a verdict: smaller, moved, gone, different,
misframed, opportunity, unchanged. If the definition was wrong,
**abandon** the object (status `abandoned`, `collapse` filled) and create
a new one. Do not patch a dead framing. Set `good_enough: false` on
candidates the results rule out; if the baseline suffices, the problem
is `solved`, and saying so is a result.

**M6: seeding.** Every anomaly or failed experiment that surprised
someone becomes a possible offspring: "why did X vary, and can it be
used?" Create it with `--origin seed:P-xxx/Ey`. Failures are the main
source of new problems. A surprise that points to a one-line fix is a
candidate on the existing problem, not a seed.

**Select.** Score active problems 0–5 on V (practical value), I
(information value of its next experiment), D (distance from established
formulations), F (falsifiability), C (cost to test) and E (effort to
apply: the cheapest candidate not yet shown insufficient). The script
ranks them by S = V + I + D + F − C − E (weights in garden.json). Spend
the next session on the top one. Mark the rest `dormant` rather than
deleting them.

## Epistemic friction: the non-negotiables

1. **Banned first category.** Nothing from `conventional_solutions` may
   be presented as the answer. It can come back later only if an
   experiment justifies it.
2. **Name the broken assumption.** Every mutation, collision and
   candidate idea cites the assumption IDs it breaks.
3. **Mechanism, not application.** For any idea, state the "known
   technique applied to a known domain" version of it. Then say in one
   sentence what differs at the level of *mechanism*. If nothing
   differs, say so plainly and move on.
4. **Falsifier.** Every hypothesis and idea states the observation that
   would kill it.
5. **Honest novelty.** Never claim something is new. If you can search,
   do a quick prior-art check and record "known as …" or "not found in a
   quick search". Mark prior art you only remember as "from memory".
6. **Terse over eloquent.** Short entries in the JSON. Elegance earns no
   points; discovering an unverified assumption does.
7. **Simplest sufficient change.** Complexity earns no points either.
   Every candidate names its rung; one that adds or builds says why
   removing, reconfiguring or reusing would not do. Between candidates
   of similar value, the cheaper wins. An unusual framing is welcome;
   unusual machinery has to pay for itself.

## The reality gate

Never invent an experiment result, and never write "this would likely
show…" into a `result` field. Experiments of kind calculation,
simulation or desk-research you may run yourself in the session: write
the code or do the search, record what actually came out, and state the
assumptions it rests on. Save calculation and simulation code in
`<garden>/experiments/` with its assumptions in the docstring, so the
user can rerun it with different numbers. For desk research, prefer
primary sources (the actual library source, specs, vendor docs) over
summaries, and cite file and line. Everything else waits for the user. Ending a
session at the gate, with clear experiments queued, is the process
working. It is not a failure to finish.

## Ending a session

1. `SCRIPT --garden D validate`. Fix errors; address or knowingly accept warnings.
2. `SCRIPT --garden D report`.
3. Tell the user, briefly: what changed in the problem understanding;
   the top-ranked problem and why; the cheapest candidate so far
   against the baseline; the experiments waiting at the gate, with what
   to bring back (numbers, recordings, observations); and which
   conventional answer was set aside.

## Without file access

If you cannot write files (for example in a chat without code
execution), keep the same structure but print the full JSON of each
created or changed problem object at the end of the turn, so the user
can paste it back next session.

Work in the user's language. Keep JSON keys in English.
