# ECLIPSE

**Evolve problems instead of solving them.**

ECLIPSE (Existence-driven Computational Problem Elimination) is a method
for problems that resist the obvious fixes. Instead of asking an AI for
solutions, you build a falsifiable model of *why the problem exists*,
mutate and collide its assumptions, and design experiments that can
prove your framing wrong. The result is a **population of problems**
that evolves across sessions, ranked by what is worth pursuing next.

> AI should not mainly search for solutions. It should search for changes
> in reality that make the problem stop existing.

This repository contains:

| | |
|---|---|
| [`METHOD.md`](METHOD.md) | The formal specification: terms, mechanisms, lifecycle, normative rules, conformance |
| [`plugins/eclipse/`](plugins/eclipse/) | A Claude Code plugin with the `/eclipse` skill, installable from this repo |
| [`…/references/problem.schema.json`](plugins/eclipse/skills/eclipse/references/problem.schema.json) | JSON Schema for problem objects (plus `garden.schema.json`) |
| [`…/scripts/garden.py`](plugins/eclipse/skills/eclipse/scripts/garden.py) | Reference tool: stores the population, ranks it, enforces the rules (stdlib Python) |
| [`examples/`](examples/) | Two real gardens, including one that runs the full loop with in-session experiments |
| [`tests/`](tests/), [`plugins/eclipse/evals/`](plugins/eclipse/evals/) | Unit tests for the tool, behavioural evals for the skill |

## How it works

```
phenomenon → M1 existence model → M2 mutation → M3 collision
           → M4 discriminating experiment → ── REALITY GATE ──
           → M5 collapse (did it shrink, move, vanish, turn out misframed?)
           → M6 seed new problems from surprises → select → M4 …
```

- **M1** builds a model of what must be true for the problem to exist:
  observations, competing hypotheses, assumptions, constraints. It
  writes down the conventional answers and **bans them as the first
  answer**, but keeps the cheapest one as the **baseline** that
  everything else has to beat.
- **M2** applies six operators to the *conditions* of the problem:
  inversion, elimination, substitution, relocation, amplification and
  decomposition.
- **M3** collides contradicting worlds and looks for a construction
  where both hold (separation in time, space, condition, scale or
  function).
- **M4** designs experiments that discriminate between hypotheses, with
  predictions written down *before* anything runs.
- **M5/M6** record what reality said, abandon dead framings instead of
  patching them, and turn anomalies into new problems.
- **Select** ranks problems by `S = V + I + D + F − C − E`: value,
  information value, distance from the usual framing, falsifiability,
  minus the cost to test, minus the effort to apply the cheapest known
  way out.

Three rules carry the method:
- **Epistemic friction:** reward discovering unverified assumptions, not
  producing plausible ideas.
- **The reality gate:** the AI never invents an experiment result.
- **Simplest sufficient change:** ways out are sought up a ladder, from
  remove, reconfigure and reuse to add and build. Anything that adds or
  builds must say why the lower rungs would not do. An unusual framing
  is welcome; unusual machinery has to pay for itself.

## When to use it

Good fits: you have tried the obvious fixes; two requirements seem to
fight and everyone has accepted the trade-off; you suspect you are
asking the wrong question; you can run cheap experiments over days or
weeks.

Poor fits: a bug, a feature, a lookup, anything needed within the hour,
anything that can never be tested, or a problem whose cheapest obvious
fix is already good enough.

## Install

**Claude Code, as a plugin** (recommended):

```
/plugin marketplace add rangsjo/eclipse-method
/plugin install eclipse@eclipse-method
```

If the repository is private, your local git needs access to it.

**Claude Code, as a plain skill:** copy `plugins/eclipse/skills/eclipse/`
to `~/.claude/skills/eclipse/` (all projects) or to
`<project>/.claude/skills/eclipse/` (one project).

**claude.ai / the Claude app:** zip the `plugins/eclipse/skills/eclipse/`
folder (with `eclipse/SKILL.md` inside the zip) and upload it as a custom
skill. Without persistent files, Claude prints the problem objects as
JSON at the end of each session so you can paste them back.

The tool needs Python 3.9+ and nothing else. `garden.py validate
--schema` also uses `jsonschema` if installed.

## Use

**Session 1 (30–60 min).** Type `/eclipse` and describe a
*phenomenon*, not a wish. For example: "Some customers get the same
receipt email two or three times." Claude builds the existence model,
asks you 2–4 sharp questions, mutates and collides the problem, plans
experiments, runs the ones it can (calculations, simulations,
research), and stops at the reality gate.

**Between sessions.** Run the experiments that need the real world.
Bring back numbers and surprises.

**Session 2+.** "/eclipse: results for P-004/E1: …" Claude records the
results, issues verdicts, seeds new problems from anomalies, and
re-ranks the population.

`<garden>/population.md` always shows the ranking, the lineage tree and
the experiments waiting to run. `garden.py html` writes the same garden as one
HTML page (`garden.html`): each problem's hypotheses, assumptions,
experiments with their predictions, and candidates plotted on the
simplicity ladder. It has no scripts and loads nothing from outside, so
it can be opened from disk or shared as a file.

## Examples

Both examples are invented scenarios, made up to show the method. No
real organisation, system or person is behind them. The experiments
that ran in session are real: their code is in each garden's
`experiments/` folder, and the results are what it printed.

- [`examples/duplicate-receipts`](examples/duplicate-receipts/population.md):
  a software problem. A web shop's worker sometimes emails the same
  receipt twice. Three experiments run in session against the real
  Python `smtplib` client and a local stand-in for the mail relay
  showed that `timeout=10` limits each read, not the send, and that a
  send the client reports as failed may already have been delivered.
  Both sender-side fixes tried made the same second copy, so "exactly
  once" was the wrong target: the root is *misframed*, the main track
  became making a repeat say that it is one, and a seeded problem
  narrows down how long a job can run.
- [`examples/empty-meeting-rooms`](examples/empty-meeting-rooms/population.md):
  a product problem. Nobody can find a free meeting room, yet a third
  of the booked rooms are empty. A calculation with Erlang's loss
  formula showed that releasing every empty booking is worth about
  three rooms but still leaves one search in seven failing at peak.
  Neither competing prediction held, the problem came out *smaller*,
  and the rest of the shortage was seeded as a new problem: the week
  has a peak, and Monday and Friday have less room to spare than they
  seem to.

## Development

```bash
python3 -m unittest discover -s tests -v       # tool + example gardens
claude plugin validate .                       # marketplace + plugin manifests
claude plugin eval plugins/eclipse \
  --allow-tools Bash Write Edit --runs 1       # behavioural evals (uses your Claude account)
```

The method, the schema and the tool share one version number (see
[CHANGELOG.md](CHANGELOG.md)).

## Status and honesty

Version 0.2.0, experimental. The parts are not new: they borrow from
TRIZ, SCAMPER, Goldratt's evaporating cloud, Platt's strong inference
and evolutionary search ([METHOD.md §11](METHOD.md#11-relation-to-prior-work)).
What ECLIPSE specifies is the combination, and whether it beats plain
AI-assisted problem solving is an open question. The fair test is to
run the same problem both ways.

The method came out of a conversation about whether AI can think
genuinely new thoughts instead of interpolating known ones. It was then
tested on two real problems before being written down here.

## License

MIT
