# Problem object schema

One JSON file per problem in `<garden>/problems/P-NNN.json`. Create
problem objects with `garden.py new`, then fill them in by editing the
JSON. Keep the entries short.

This page is the readable version. The normative definition is
`problem.schema.json` (JSON Schema 2020-12) in this folder, and
`garden.schema.json` covers `garden.json`. Check a garden against both
with `garden.py validate --schema`.

```jsonc
{
  "id": "P-002",
  "title": "Phone mic as speech-onset detector",   // short label
  "parent": "P-001",                                // null for roots
  "origin": "collision:always-ready x full-quality", // intake | mutation:<op> | collision:<short> | seed:P-001/E2
  "created": "2026-11-30",
  "status": "active",            // active | dormant | eliminated | abandoned | solved
  "phenomenon": "what is observed, not what should be done",
  "statement": "current one-sentence formulation (allowed to be wrong)",

  "observations": [
    {"id": "O1", "text": "...", "source": "measured"}        // measured | reported | assumed
  ],
  "measurable_effect": "the number that would change if the problem went away",
  "causal_hypotheses": [
    {"id": "H1", "text": "...", "status": "open", "falsifier": "what would kill it"}  // open | supported | refuted
  ],
  "assumptions": [
    {"id": "A1", "text": "...", "verified": false, "kind": "technical"}  // physical | technical | economic | organizational | human | goal
  ],
  "constraints": [
    {"id": "C1", "text": "...", "type": "assumed"}            // hard | soft | assumed
  ],
  "conventional_solutions": ["what a normal assistant would propose: banned first"],
  "candidates": [                   // changes in reality that would make the problem go away
    {"text": "the cheapest conventional fix", "rung": "reconfigure", "effort": 1,
     "conventional": true, "good_enough": null},                 // the baseline
    {"text": "...", "rung": "add", "effort": 3, "conventional": false, "good_enough": null,
     "why_not_lower": "why removing, reconfiguring or reusing would not do", "source": "collision 2"}
  ],                                // rung: remove | reconfigure | reuse | add | build; good_enough: true | false | null

  "transformations": [
    {"operator": "decomposition", "world": "...", "breaks": ["A1"], "question": "...?"}
  ],                                // inversion | elimination | substitution | relocation | amplification | decomposition
  "collisions": [
    {"worlds": ["...", "..."], "conflict": "...", "construction": "...", "question": "...?", "spawned": "P-003"}
  ],
  "experiments": [
    {
      "id": "E1",
      "kind": "measurement",        // calculation | simulation | measurement | prototype | observation | organizational | desk-research
      "question": "what we will know afterwards",
      "discriminates": ["H1", "H2"],
      "predictions": {"H1": "...", "H2": "..."},
      "cost": "2 h, no money",
      "status": "planned",          // planned | running | done | dropped
      "result": null,               // filled only from reality, never predicted
      "anomalies": []               // surprises: the raw material for M6
    }
  ],
  "collapse": null,                 // {"verdict": "misframed", "note": "...", "date": "..."}; verdicts in operators.md
  "scores": {"V": 4, "I": 4, "D": 3, "F": 5, "C": 1, "E": 1},
  "score_notes": "why these numbers",
  "offspring": ["P-004"],
  "history": [{"date": "2026-11-30", "event": "created (collision:...)"}]
}
```

Optional fields you may add when useful:

- `prior_art`: list of `{text, source}`.
- `mechanism_note`: the one-sentence, mechanism-level difference from the known version.
- `note` and `source` on a candidate: why its `good_enough` changed,
  and where it came from (M1, a collision, an experiment).
- `holds` on an assumption: once `verified` is true, whether it turned
  out true (`true`) or false (`false`). A false assumption is a finding;
  keep it rather than deleting it.
- `note` on an assumption, hypothesis or experiment: why its status
  changed (for example "Refuted by user, 2026-12-01").
- An experiment with `status: "dropped"` keeps `result: null` and a
  `note` saying why it no longer decides anything.
