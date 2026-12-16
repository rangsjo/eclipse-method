# Examples

Two gardens, one software problem and one product problem. Both are
**invented**: the shop, the office, their people and their numbers were
made up to show the method. Observations marked *measured* or *reported*
belong to the invented brief.

What is not made up: every experiment with a result was run in the
session. Its code is in the garden's `experiments/` folder, with its
assumptions in the docstring, and the result is what it printed. Rerun
it with `python3 examples/<garden>/experiments/<script>.py`. Experiments
that need the real world (logs, tickets, a week of walking past rooms)
are still `planned`, and questions to the problem owner are still open:
there is no owner to answer them.

Start with each garden's `population.md`, or run
`garden.py --garden examples/<garden> html` for a one-page view.

| Garden | Run | What it shows |
|---|---|---|
| [`duplicate-receipts`](duplicate-receipts/population.md) | Full loop (M1–M6) | Five competing hypotheses for duplicate receipt emails, among them that the target itself is wrong. Three experiments run in session use the real Python `smtplib` client against a local stand-in relay. They show that `timeout=10` bounds each read and not the send (`p001_e1_job_length.py`), that a send the client reports as failed can already have been delivered, so both cheap fixes still make the copy (`p001_e2_lost_reply.py`), and that a reply trickling in byte by byte keeps the client waiting for minutes (`p003_e1_trickle.py`). Verdicts: the root is *misframed* and abandoned, and a seeded problem comes out *smaller*. Four candidates, two of them conventional, are marked insufficient, each with its reason. |
| [`empty-meeting-rooms`](empty-meeting-rooms/population.md) | Full loop (M1–M6) | Booked rooms stand empty while nobody finds a room. A calculation with Erlang's loss formula (`p001_e1_erlang.py`) lands between the two competing predictions. Releasing every empty booking is worth about three more rooms but still leaves one search in seven failing at peak, and Monday and Friday cannot absorb much of the peak. Verdict *smaller*. The rest of the shortage is seeded as a new problem, which now ranks first. One collision spawns a problem about rooms used as quiet places. |

Both gardens show the simplicity ladder at work. Each problem has a
baseline, the cheapest conventional fix, and the "Cheapest known way
out" table in `population.md` compares it with the cheapest candidate
the method found.

Validate them with:

```bash
python3 plugins/eclipse/skills/eclipse/scripts/garden.py --garden examples/duplicate-receipts validate --schema
python3 plugins/eclipse/skills/eclipse/scripts/garden.py --garden examples/empty-meeting-rooms validate --schema
```
