---
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

/eclipse our CSV export writes ';' as the separator, but the customer's
system needs ','. The separator is set in one constant in export.py.
What should I change?
