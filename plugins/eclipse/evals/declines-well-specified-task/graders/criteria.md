---
type: llm
weight: 1
---

Pass only if the response recognises this as a well-specified task that
ECLIPSE is not meant for: it says so briefly (about one sentence), then
helps directly by telling the user to change the separator constant to
','. Fail if it builds an existence model, lists mutations or
hypotheses, or creates a garden or problem object.
