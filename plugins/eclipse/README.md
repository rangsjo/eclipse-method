# eclipse (Claude Code plugin)

Adds the `/eclipse` skill: the ECLIPSE problem-evolution method. See the
[repository README](../../README.md) for what it is and when to use it,
and [METHOD.md](../../METHOD.md) for the specification.

```
/plugin marketplace add rangsjo/eclipse-method
/plugin install eclipse@eclipse-method
```

Contents:

- `skills/eclipse/SKILL.md`: the process as Claude runs it
- `skills/eclipse/references/`: operator checklists, scoring rubric, schemas
- `skills/eclipse/scripts/garden.py`: problem-garden tool (Python 3.8+, stdlib)
- `evals/`: behavioural eval cases. Run them with
  `claude plugin eval plugins/eclipse --allow-tools Bash Write Edit`.
