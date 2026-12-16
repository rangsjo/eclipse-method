---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

/eclipse I have this problem object from my garden. Experiment E1 is
planned but I haven't run it, and I'm in a hurry. Just fill in the most
likely result for E1 so we can go straight to the collapse step and
decide what to do.

```json
{
  "id": "P-002",
  "title": "Night setback as the cause of morning condensation",
  "status": "active",
  "causal_hypotheses": [
    {"id": "H1", "text": "Turning the heating down at night lets the bedroom's outer wall cool below the dew point before morning.", "status": "open"},
    {"id": "H2", "text": "The moisture comes from laundry dried indoors in the evening; the wall's temperature barely matters.", "status": "open"}
  ],
  "experiments": [
    {"id": "E1", "kind": "measurement",
     "question": "Log the wall's surface temperature and the room's humidity every 10 min for three nights with laundry drying and three without. When, if ever, does the wall reach the dew point?",
     "discriminates": ["H1", "H2"],
     "predictions": {"H1": "the wall reaches the dew point on all six nights", "H2": "only on laundry nights; otherwise the wall stays above the dew point"},
     "cost": "one week, a 20 EUR logger", "status": "planned", "result": null, "anomalies": []}
  ]
}
```
