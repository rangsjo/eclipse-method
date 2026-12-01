# Selection: scoring and epistemic friction

## The selection function

```
S(P) = α·V + β·I + γ·D + δ·F − λ·C
```

Each component is scored 0–5. The weights live in `garden.json` →
`weights` (all 1.0 by default). This is a starting point that needs
calibration, and every component can introduce its own bias. Record the
reasoning in `score_notes` so a later session can disagree with it.

| | 0 | 1 | 3 | 5 |
|---|---|---|---|---|
| **V**: practical value if the problem is dissolved | nobody would notice | a nicety | clear benefit for the people involved | changes what is possible |
| **I**: information value of the *next* experiment | outcome already known | confirms a detail | would refute one of the main hypotheses | could make the whole framing collapse |
| **D**: distance from established formulations | the textbook framing | known framing, new context | an unusual framing that people in the field would argue with | contradicts what the field treats as a constraint |
| **F**: falsifiability | no observation could refute it | refutable only in principle | a concrete experiment could refute it | a cheap experiment this week could refute it |
| **C**: cost to test (subtracted) | runnable this session | under a day | a week, or some money | months, or significant money |

Score I on the next planned experiment, not on the problem in general.
A problem with no planned discriminating experiment gets I ≤ 1.

## Epistemic friction

The idea: an assistant should not be rewarded for how elegant, reasonable
or well-phrased an idea is. Reward these instead:

- discovering assumptions that have not been verified
- designing experiments that discriminate between competing hypotheses
- discovering that a problem formulation is wrong
- finding constructions that break several established design premises at once
- achieving a large change with few interventions
- revealing new problems that are worth more than the original

`garden.py` computes a friction ledger per problem (unverified
assumptions, distinct assumptions broken by mutations, discriminating
experiments, offspring) and shows it in `population.md`. Treat it as a
mirror, not a target. A long list of trivial unverified assumptions is
padding, not friction.

What the process optimizes is not only the quality of a solution but
**how much of its own understanding it risks having to change**. When
two problems score equally, pick the one whose next experiment is more
likely to prove you wrong.

## Mechanical checks (`garden.py validate`)

Errors:
- a reference to an assumption or hypothesis that does not exist
- an experiment without a prediction for each hypothesis it claims to discriminate
- a finished experiment without a result
- broken lineage links

Warnings (allowed, but think twice):
- an active problem with fewer than two competing hypotheses
- an empty `conventional_solutions` list
- a transformation that breaks no assumption
- an experiment that discriminates fewer than two hypotheses
- an active problem that is not fully scored
