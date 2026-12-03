# Examples

Both gardens come from **Kåpan**, an app that replaces the built-in
PMR446 radio of hearing protectors with a phone: Bluetooth to the muffs,
voice over 4G/5G through a LiveKit server, and automatic ducking of
music when someone talks. File references inside the problem objects
(`client/src/useChannel.ts`, `docs/BESLUT.md` and so on) point into the
Kåpan repository, which is not part of this one.

Start with each garden's `population.md`.

| Garden | Run | What it shows |
|---|---|---|
| [`kapan-vox-music`](kapan-vox-music/population.md) | Cycle 1 (M1–M4) | Taking apart an accepted trade-off: an always-ready mic forces narrowband Bluetooth audio, so music sounds bad all day. Seven mutations, three collisions (one deliberately not spawned), two offspring, five queued experiments. One desk-research experiment ran in session and turned up a risk in the existing iOS audio setup. Stops at the reality gate. |
| [`kapan-coverage`](kapan-coverage/population.md) | Full loop (M1–M6) | Answers from the problem owner falsify an assumption and refute a hypothesis in M1. Three experiments run in session: an outage model built from the LiveKit client and server source (`experiments/p001_e1_outage.py`), a bitrate check, and a link budget (`experiments/p002_e1_linkbudget.py`). Verdicts: the root is *misframed* and abandoned, and one offspring is *smaller* and dormant. Two anomalies seed new problems. One conventional fix comes back because an experiment justified it. |

Both gardens were rescored under 0.2.0 with effort to apply (E) and
`candidates`; each problem's history records it. Writing `why_not_lower`
for two `add` candidates turned up cheaper rungs; see the "Cheapest known
way out" table in each `population.md`.

Validate them with:

```bash
python3 plugins/eclipse/skills/eclipse/scripts/garden.py --garden examples/kapan-coverage validate --schema
```
