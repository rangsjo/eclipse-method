# Changelog

The method (METHOD.md), the schemas and the reference tool share one
version number.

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
- Examples: two gardens from the Kåpan project.
- Unit tests, CI, and behavioural eval cases for the skill.

Lessons from the two test runs that shaped this version: predictions
are recorded before in-session experiments run; experiment code lives
in the garden; desk research prefers primary sources; and assumptions
carry `holds` once verified.
