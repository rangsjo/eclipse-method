# Changelog

The method (METHOD.md), the schemas and the reference tool share one
version number.

## Unreleased

- `garden.py html [-o FILE]` writes the garden as one static HTML page:
  the ranked population with each problem's cheapest way out, a chart of
  those ways out on the simplicity ladder (rung against effort, next to
  the baseline), the lineage tree, the reality gate, and every problem
  with its hypotheses, assumptions, observations, constraints,
  experiments (predictions, then results) and candidates. No scripts and
  no outside resources; all text is escaped. Light and dark themes.
- New examples: two invented gardens, one software problem
  (`duplicate-receipts`) and one product problem (`empty-meeting-rooms`),
  each run through the full loop with experiments that really ran in
  session. They replace the earlier examples, which referred to a
  project outside this repository.
- The examples in `operators.md`, `schema.md` and the
  `reality-gate-holds` eval are now generic as well.

## 0.2.0 (2026-12-03)

Favour cheap and simple ways out.

- New score **E**, effort to apply: the cost and complexity of the
  cheapest candidate not yet shown insufficient. `S = V + I + D + F − C − E`.
  C stays the cost to *learn*; E is the cost to *act*. Ties on S and C go
  to the lower E.
- New field `candidates`: changes in reality that would make a problem
  go away, each with a rung, an effort (0–5) and `good_enough`
  (true, false or unknown).
- **Simplicity ladder** (METHOD.md §4.8): remove → reconfigure → reuse →
  add → build. Candidates are sought from the bottom up, and `add` or
  `build` candidates must say why the lower rungs would not do.
- **Baseline:** M1 records the cheapest conventional fix as a candidate.
  One intake question asks whether it would be good enough; if it is,
  ECLIPSE stops. M4 checks the baseline first when that is cheap, and M5
  marks the problem `solved` when the baseline suffices.
- Friction rule **R7, simplest sufficient change**.
- `population.md` gets an E column and a "Cheapest known way out" table
  comparing each problem's cheapest candidate with its baseline.
- `validate` warns about a missing baseline, a baseline marked good
  enough on an active problem, `add`/`build` candidates without
  `why_not_lower`, and an E that disagrees with the cheapest candidate.
- Compatible with 0.1.0 gardens: `candidates` and `scores.E` are
  optional in the schema; a missing E counts as 0 and triggers a warning.
- Both examples rescored with E and candidates. Writing `why_not_lower`
  for `add` candidates turned up cheaper rungs in each.
- New eval: `climbs-the-ladder`.

## 0.1.0 (2026-12-01)

First formal release.

- METHOD.md: terms, the six mechanisms plus selection, problem and
  experiment lifecycles, epistemic friction rules R1–R6, the reality
  gate, conformance rules, relation to prior work.
- JSON Schemas for problem objects and garden metadata (2020-12).
- Claude Code plugin `eclipse` with the `/eclipse` skill, installable
  from this repository as a marketplace.
- `garden.py`: init, new, log, status, list, tree, show, report, and
  validate (`--schema` checks against the JSON Schemas).
- Two example gardens.
- Unit tests, CI, and behavioural eval cases for the skill.

Lessons from the two test runs that shaped this version: predictions
are recorded before in-session experiments run; experiment code lives
in the garden; desk research prefers primary sources; and assumptions
carry `holds` once verified.
