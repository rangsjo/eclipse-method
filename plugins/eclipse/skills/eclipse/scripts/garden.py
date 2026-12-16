#!/usr/bin/env python3
"""ECLIPSE problem garden: storage, ranking and integrity checks.

The thinking (mutating, colliding, planning experiments) is done by Claude
following SKILL.md. This script only does the deterministic parts:

  - allocate problem IDs and keep parent/offspring links consistent
  - rank the population by S(P) = aV + bI + gD + dF - lC - mE
  - show each problem's cheapest known candidate next to its baseline
  - enforce the epistemic-friction rules that can be checked mechanically
  - render population.md, the human-readable overview, and garden.html

Stdlib only (validate --schema additionally needs the `jsonschema` package).
Usage:  garden.py [--garden DIR] <command> [args]
Spec:   METHOD.md in https://github.com/rangsjo/eclipse-method
"""

import argparse
import datetime as _dt
import json
import os
import re
import sys
from pathlib import Path

VERSION = "0.2.0"
SCHEMA_DIR = Path(__file__).resolve().parent.parent / "references"

OPERATORS = ["inversion", "elimination", "substitution", "relocation",
             "amplification", "decomposition"]
STATUSES = ["active", "dormant", "eliminated", "abandoned", "solved"]
VERDICTS = ["smaller", "moved", "gone", "different", "misframed",
            "opportunity", "unchanged"]
EXPERIMENT_KINDS = ["calculation", "simulation", "measurement", "prototype",
                    "observation", "organizational", "desk-research"]
EXPERIMENT_STATUSES = ["planned", "running", "done", "dropped"]
SCORE_KEYS = ["V", "I", "D", "F", "C", "E"]
DEFAULT_WEIGHTS = {"V": 1.0, "I": 1.0, "D": 1.0, "F": 1.0, "C": 1.0, "E": 1.0}
# The simplicity ladder, cheapest rung first (METHOD.md §4.8).
RUNGS = ["remove", "reconfigure", "reuse", "add", "build"]


def today():
    return _dt.date.today().isoformat()


# ---------------------------------------------------------------- storage

class Garden:
    def __init__(self, root):
        self.root = Path(root)
        self.meta_path = self.root / "garden.json"
        self.problems_dir = self.root / "problems"
        self.log_path = self.root / "log.md"
        self.report_path = self.root / "population.md"

    def exists(self):
        return self.meta_path.is_file()

    def meta(self):
        return json.loads(self.meta_path.read_text(encoding="utf-8"))

    def save_meta(self, meta):
        _write_json(self.meta_path, meta)

    def ids(self):
        if not self.problems_dir.is_dir():
            return []
        return sorted(p.stem for p in self.problems_dir.glob("P-*.json"))

    def load(self, pid):
        path = self.problems_dir / f"{pid}.json"
        if not path.is_file():
            sys.exit(f"error: no problem {pid} in {self.problems_dir}")
        return json.loads(path.read_text(encoding="utf-8"))

    def save(self, problem):
        _write_json(self.problems_dir / f"{problem['id']}.json", problem)

    def all(self):
        return [self.load(pid) for pid in self.ids()]

    def next_id(self):
        nums = [int(m.group(1)) for pid in self.ids()
                if (m := re.fullmatch(r"P-(\d+)", pid))]
        return f"P-{(max(nums) + 1 if nums else 1):03d}"

    def append_log(self, line):
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(f"- {today()} {line}\n")


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def blank_problem(pid, title, phenomenon, parent=None, origin="intake"):
    return {
        "id": pid,
        "title": title,
        "parent": parent,
        "origin": origin,
        "created": today(),
        "status": "active",
        "phenomenon": phenomenon,
        "statement": "",
        "observations": [],
        "measurable_effect": "",
        "causal_hypotheses": [],
        "assumptions": [],
        "constraints": [],
        "conventional_solutions": [],
        "candidates": [],
        "transformations": [],
        "collisions": [],
        "experiments": [],
        "collapse": None,
        "scores": {k: None for k in SCORE_KEYS},
        "score_notes": "",
        "offspring": [],
        "history": [{"date": today(), "event": f"created ({origin})"}],
    }


# ---------------------------------------------------------------- scoring

def score(problem, weights):
    s = dict(problem.get("scores") or {})
    # Gardens from 0.1.0 have no E key at all: count it as 0 (validate warns).
    # An E that is present but null means "not scored yet", as for the others.
    s.setdefault("E", 0)
    if any(s.get(k) is None for k in SCORE_KEYS):
        return None
    w = {**DEFAULT_WEIGHTS, **weights}
    return round(w["V"] * s["V"] + w["I"] * s["I"] + w["D"] * s["D"]
                 + w["F"] * s["F"] - w["C"] * s["C"] - w["E"] * s["E"], 2)


def cheapest(problem, conventional):
    """The cheapest candidate not yet shown insufficient (good_enough is not
    false), among the conventional ones (the baseline) or the others."""
    pool = [c for c in problem.get("candidates", [])
            if bool(c.get("conventional")) == conventional
            and c.get("good_enough") is not False
            and isinstance(c.get("effort"), (int, float))]
    rung = {r: i for i, r in enumerate(RUNGS)}
    return min(pool, key=lambda c: (c["effort"], rung.get(c.get("rung"), 99)),
               default=None)


def friction(problem):
    """Counts of the things epistemic friction rewards (see scoring.md)."""
    exps = problem.get("experiments", [])
    return {
        "unverified": sum(1 for a in problem.get("assumptions", [])
                          if not a.get("verified")),
        "broken": len({b for t in problem.get("transformations", [])
                       for b in t.get("breaks", [])}),
        "refuted": sum(1 for h in problem.get("causal_hypotheses", [])
                       if h.get("status") == "refuted"),
        "discriminating": sum(1 for e in exps
                              if len(e.get("discriminates", [])) >= 2
                              and e.get("status") != "dropped"),
        "offspring": len(problem.get("offspring", [])),
    }


# ---------------------------------------------------------------- validate

def validate(garden):
    errors, warnings = [], []
    problems = {p["id"]: p for p in garden.all()}
    for pid, p in problems.items():
        where = f"{pid}:"
        if p.get("status") not in STATUSES:
            errors.append(f"{where} status '{p.get('status')}' not in {STATUSES}")
        if p.get("parent") and p["parent"] not in problems:
            errors.append(f"{where} parent {p['parent']} does not exist")
        elif p.get("parent") and pid not in problems[p["parent"]].get("offspring", []):
            errors.append(f"{where} parent {p['parent']} does not list it as offspring")
        for child in p.get("offspring", []):
            if child not in problems:
                errors.append(f"{where} offspring {child} does not exist")

        for key, prefix in (("observations", "O"), ("causal_hypotheses", "H"),
                            ("assumptions", "A"), ("constraints", "C"),
                            ("experiments", "E")):
            seen = set()
            for item in p.get(key, []):
                iid = item.get("id", "")
                if not re.fullmatch(prefix + r"\d+", iid):
                    errors.append(f"{where} {key} id '{iid}' should look like {prefix}1")
                if iid in seen:
                    errors.append(f"{where} duplicate id {iid} in {key}")
                seen.add(iid)

        hyp_ids = {h["id"] for h in p.get("causal_hypotheses", []) if "id" in h}
        asm_ids = {a["id"] for a in p.get("assumptions", []) if "id" in a}

        for a in p.get("assumptions", []):
            if "holds" in a and not a.get("verified"):
                errors.append(f"{where} assumption {a.get('id')} has 'holds' but is not verified")
        for h in p.get("causal_hypotheses", []):
            if h.get("status") not in ("open", "supported", "refuted"):
                errors.append(f"{where} hypothesis {h.get('id')} status '{h.get('status')}' "
                              "not in ['open', 'supported', 'refuted']")
        if p.get("status") in ("abandoned", "eliminated") and not p.get("collapse"):
            warnings.append(f"{where} is {p['status']} but has no collapse verdict explaining why")

        if p.get("status") == "active" and len(hyp_ids) < 2:
            warnings.append(f"{where} fewer than 2 competing hypotheses; "
                            "nothing for an experiment to discriminate between")
        if p.get("status") == "active" and not p.get("conventional_solutions"):
            warnings.append(f"{where} no conventional_solutions recorded; "
                            "the banned-first list is empty")

        for t in p.get("transformations", []):
            if t.get("operator") not in OPERATORS:
                errors.append(f"{where} transformation operator '{t.get('operator')}' not in {OPERATORS}")
            if not t.get("breaks"):
                warnings.append(f"{where} transformation '{t.get('operator')}' breaks no assumption; "
                                "it is probably a reworded solution")
            for b in t.get("breaks", []):
                if b not in asm_ids:
                    errors.append(f"{where} transformation breaks unknown assumption {b}")

        for c in p.get("collisions", []):
            sp = c.get("spawned")
            if sp and sp not in problems:
                errors.append(f"{where} collision spawned {sp} which does not exist")

        active = p.get("status") == "active"
        cands = p.get("candidates", [])
        for c in cands:
            label = f"candidate '{str(c.get('text', ''))[:50]}'"
            if c.get("rung") not in RUNGS:
                errors.append(f"{where} {label} rung '{c.get('rung')}' not in {RUNGS}")
            eff = c.get("effort")
            if not isinstance(eff, (int, float)) or not 0 <= eff <= 5:
                errors.append(f"{where} {label} effort={eff!r} must be 0-5")
            if c.get("good_enough") not in (True, False, None):
                errors.append(f"{where} {label} good_enough must be true, false or null")
            if c.get("rung") in ("add", "build") and not c.get("why_not_lower"):
                warnings.append(f"{where} {label} is rung '{c['rung']}' but has no why_not_lower: "
                                "say why removing, reconfiguring or reusing would not do")
            if active and c.get("conventional") and c.get("good_enough") is True:
                warnings.append(f"{where} baseline {label} is marked good enough, yet the problem "
                                "is still active; if it suffices, the problem is solved")
        if active and not any(c.get("conventional") for c in cands):
            warnings.append(f"{where} no baseline: record the cheapest conventional fix as a "
                            "candidate with conventional: true")

        for e in p.get("experiments", []):
            eid = e.get("id", "?")
            if e.get("kind") not in EXPERIMENT_KINDS:
                errors.append(f"{where}{eid} kind '{e.get('kind')}' not in {EXPERIMENT_KINDS}")
            if e.get("status") not in EXPERIMENT_STATUSES:
                errors.append(f"{where}{eid} status '{e.get('status')}' not in {EXPERIMENT_STATUSES}")
            disc = e.get("discriminates", [])
            for h in disc:
                if h not in hyp_ids:
                    errors.append(f"{where}{eid} discriminates unknown hypothesis {h}")
            if len(disc) < 2:
                warnings.append(f"{where}{eid} discriminates fewer than 2 hypotheses; "
                                "it can confirm but not choose")
            preds = e.get("predictions") or {}
            missing = [h for h in disc if h not in preds]
            if missing:
                errors.append(f"{where}{eid} has no prediction for {', '.join(missing)}")
            if e.get("status") == "done" and not e.get("result"):
                errors.append(f"{where}{eid} is done but has no result")
            if e.get("status") in ("planned", "running") and e.get("result"):
                errors.append(f"{where}{eid} has a result but status '{e.get('status')}'")

        col = p.get("collapse")
        if col and col.get("verdict") not in VERDICTS:
            errors.append(f"{where} collapse verdict '{col.get('verdict')}' not in {VERDICTS}")

        scores = p.get("scores") or {}
        for k in SCORE_KEYS:
            v = scores.get(k)
            if v is not None and (not isinstance(v, (int, float)) or not 0 <= v <= 5):
                errors.append(f"{where} score {k}={v!r} must be 0-5")
        if active and "E" not in scores:
            warnings.append(f"{where} scores have no E (effort to apply, new in 0.2.0); "
                            "S counts it as 0 until it is scored")
        if active and any(scores.get(k) is None for k in SCORE_KEYS
                          if k in scores or k != "E"):
            warnings.append(f"{where} not fully scored; it cannot be ranked")
        best = min((c for c in (cheapest(p, True), cheapest(p, False)) if c),
                   key=lambda c: c["effort"], default=None)
        if active and best and isinstance(scores.get("E"), (int, float)) \
                and scores["E"] != best["effort"]:
            warnings.append(f"{where} E={scores['E']:g}, but the cheapest candidate not shown "
                            f"insufficient has effort {best['effort']:g}")
    return errors, warnings


# ---------------------------------------------------------------- views

def lineage_lines(problems):
    by_id = {p["id"]: p for p in problems}
    roots = [p for p in problems if not p.get("parent") or p["parent"] not in by_id]
    lines = []

    def walk(p, prefix, last, is_root):
        label = f"{p['id']} {p['title']} [{p['status']}]"
        if p.get("origin") and p["origin"] != "intake":
            label += f"  <- {p['origin']}"
        lines.append(label if is_root else prefix + ("└── " if last else "├── ") + label)
        kids = [by_id[c] for c in p.get("offspring", []) if c in by_id]
        child_prefix = "" if is_root else prefix + ("    " if last else "│   ")
        for i, k in enumerate(kids):
            walk(k, child_prefix, i == len(kids) - 1, False)

    for r in roots:
        walk(r, "", True, True)
    return lines


def ranked(problems, weights):
    # Ties on S go to the cheaper test (lower C): run the cheap discriminating
    # experiment first. Then to the cheaper way out (lower E).
    order = {s: i for i, s in enumerate(STATUSES)}

    def key(p):
        s = p.get("scores") or {}
        S = score(p, weights)
        return (order.get(p.get("status"), 99),
                -(S if S is not None else -1e9),
                s.get("C") if s.get("C") is not None else 99,
                s.get("E") if s.get("E") is not None else 99,
                p["id"])
    return sorted(problems, key=key)


def candidate_cell(c):
    if c is None:
        return "_none yet_"
    enough = "; good enough" if c.get("good_enough") is True else ""
    return f"{c.get('text', '')} ({c.get('rung', '?')}, effort {c['effort']:g}{enough})"


def render_report(garden):
    meta = garden.meta()
    weights = {**DEFAULT_WEIGHTS, **meta.get("weights", {})}
    problems = garden.all()
    out = [f"# ECLIPSE garden: {meta.get('title', '')}", "",
           "_Generated by `garden.py report`. Edit the JSON in `problems/`, not this file._", ""]
    if meta.get("description"):
        out += [meta["description"], ""]

    w = weights
    out += ["## Population", "",
            f"Ranked by S = {w['V']:g}·V + {w['I']:g}·I + {w['D']:g}·D + {w['F']:g}·F − {w['C']:g}·C "
            f"− {w['E']:g}·E (each 0–5; see `references/scoring.md`).", "",
            "| ID | Problem | Status | V | I | D | F | C | E | S | Friction | Next step |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in ranked(problems, weights):
        s = p.get("scores") or {}
        S = score(p, weights)
        fr = friction(p)
        fr_txt = (f"{fr['unverified']} unverified · {fr['broken']} broken · "
                  f"{fr['discriminating']} discr. exp")
        nxt = next((f"{e['id']}: {e.get('question', '')}" for e in p.get("experiments", [])
                    if e.get("status") in ("planned", "running")), "")
        cells = [p["id"], p["title"], p["status"]] + \
                ["" if s.get(k) is None else f"{s[k]:g}" for k in SCORE_KEYS] + \
                ["" if S is None else f"{S:g}", fr_txt, nxt]
        out.append("| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |")

    live = [p for p in ranked(problems, weights) if p.get("status") in ("active", "dormant")]
    out += ["", "## Cheapest known way out", "",
            "Per problem, the cheapest candidate not yet shown insufficient, next to the "
            "baseline: the cheapest conventional fix, which every candidate has to beat. "
            "Effort is 0–5, as for E; rungs run remove → reconfigure → reuse → add → build.", ""]
    if live:
        out += ["| ID | Cheapest candidate | Baseline to beat | Cheaper than baseline? |",
                "|---|---|---|---|"]
        for p in live:
            cand, base = cheapest(p, False), cheapest(p, True)
            if cand and base:
                d = cand["effort"] - base["effort"]
                verdict = "yes" if d < 0 else "same effort" if d == 0 else "**no**"
            else:
                verdict = "–"
            cells = [p["id"], candidate_cell(cand), candidate_cell(base), verdict]
            out.append("| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |")
    else:
        out.append("_No active or dormant problems._")

    out += ["", "## Lineage", "", "```"] + lineage_lines(problems) + ["```", ""]

    gate = [(p, e) for p in problems if p.get("status") == "active"
            for e in p.get("experiments", []) if e.get("status") in ("planned", "running")]
    out += ["## Reality gate: experiments waiting to run", ""]
    if gate:
        out += ["| Experiment | Kind | Question | Discriminates | Cost | Status |",
                "|---|---|---|---|---|---|"]
        for p, e in gate:
            cells = [f"{p['id']}/{e['id']}", e.get("kind", ""), e.get("question", ""),
                     " vs ".join(e.get("discriminates", [])), e.get("cost", ""), e.get("status", "")]
            out.append("| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |")
    else:
        out.append("_None planned. Run the M4 step on the top-ranked problem._")
    out.append("")

    if garden.log_path.is_file():
        log = garden.log_path.read_text(encoding="utf-8").strip().splitlines()
        entries = [line for line in log if line.startswith("- ")]
        if entries:
            out += ["## Recent log", ""] + entries[-10:] + [""]
    garden.report_path.write_text("\n".join(out), encoding="utf-8")
    return garden.report_path


# ---------------------------------------------------------------- html

HTML_CSS = """
:root{color-scheme:light dark;--bg:#e7e4df;--panel:#fff;--ink:#171513;--ink2:#5b554f;--line:rgba(23,21,19,.14);
--accent:#c8371e;--good:#0aac23;--warn:#b07800;--bad:#dc3c3d;--muted:#8d867e;--grid:rgba(23,21,19,.1)}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme=light])){--bg:#171513;--panel:#211e1b;--ink:#eeeae4;
--ink2:#b3aca4;--line:rgba(255,255,255,.12);--accent:#e0573c;--warn:#fbb315;--grid:rgba(255,255,255,.1)}}
:root[data-theme=dark]{--bg:#171513;--panel:#211e1b;--ink:#eeeae4;--ink2:#b3aca4;--line:rgba(255,255,255,.12);
--accent:#e0573c;--warn:#fbb315;--grid:rgba(255,255,255,.1)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;
overflow-x:clip}
main{max-width:1240px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:clamp(28px,4vw,44px);line-height:1.08;margin:4px 0 8px}h2{font-size:21px;margin:0 0 6px}
h3{font-size:15px;margin:14px 0 6px}.kicker{color:var(--accent);font-weight:600}.sub{color:var(--ink2);max-width:75ch}
section{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin:16px 0}
table{width:100%;border-collapse:collapse;font-size:14px}th{text-align:left;color:var(--ink2);font-weight:600}
th,td{padding:6px 8px 6px 0;border-bottom:1px solid var(--line);vertical-align:top}td.n,th.n{text-align:right;
font-variant-numeric:tabular-nums}.scroll{overflow-x:auto}a{color:inherit;text-underline-offset:3px}
.chip{display:inline-block;border:1px solid var(--line);border-radius:99px;padding:0 8px;font-size:12.5px;
white-space:nowrap}.good{border-color:var(--good)}.bad{border-color:var(--bad)}.warn{border-color:var(--warn)}
.chip.good::before,.chip.bad::before,.chip.warn::before{content:"";display:inline-block;width:7px;height:7px;
border-radius:50%;margin-right:5px;vertical-align:1px;background:var(--good)}.chip.bad::before{background:var(--bad)}
.chip.warn::before{background:var(--warn)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:12px;align-items:start}
.card{border:1px solid var(--line);border-radius:8px;padding:10px 12px}.card ul{list-style:none;margin:0;padding:0}
.card li{padding:6px 0;border-bottom:1px solid var(--line);font-size:14px}.card li:last-child{border:0}
.note{color:var(--ink2);font-size:13px}.bar{height:8px;border-radius:4px;background:var(--accent);min-width:2px}
details{border-top:1px solid var(--line)}details>summary{cursor:pointer;padding:10px 0;font-weight:600}
.tree,.tree ul{list-style:none;margin:0;padding-left:18px}.tree{padding-left:0}.tree li{padding:2px 0}
svg text{fill:var(--ink)}svg .t2{fill:var(--ink2)}.mono{font-family:ui-monospace,monospace;font-size:13px}
td.mono{white-space:nowrap}
@media(max-width:640px){section{padding:14px}th.opt,td.opt{display:none}}
"""

STATUS_TONE = {"active": "warn", "solved": "good", "eliminated": "good", "abandoned": "bad", "dormant": "",
               "supported": "good", "refuted": "bad", "done": "good", "dropped": "", "planned": "warn",
               "running": "warn", "measured": "good", "hard": "bad"}


def _e(text):
    import html
    return html.escape("" if text is None else str(text), quote=True)


def _chip(text, tone=None):
    tone = STATUS_TONE.get(str(text), "") if tone is None else tone
    return f'<span class="chip {tone}">{_e(text)}</span>'


def _cand_state(c):
    return {True: "sufficient", False: "insufficient"}.get(c.get("good_enough"), "unknown")


def ladder_svg(points, width=680, height=230):
    """Candidates as marks on rung (x) against effort (y, 0-5). points: dicts with
    rung, effort, label, state (sufficient | insufficient | unknown) and baseline."""
    ml, mr, mt, mb = 40, 12, 16, 40
    pw, ph = width - ml - mr, height - mt - mb
    bw = pw / len(RUNGS)
    # drawn at its real size, in a scroller on narrow screens: without a script it cannot re-lay itself out
    out = [f'<div class="scroll"><svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" '
           'aria-label="'
           + _e("; ".join(f"{p['label']}: {p['rung']}, effort {p['effort']:g}, {p['state']}" for p in points))
           + '">']
    y = lambda e: mt + ph * (1 - max(0, min(5, e)) / 5)  # noqa: E731
    for e in range(6):
        out.append(f'<line x1="{ml}" x2="{ml + pw}" y1="{y(e):.1f}" y2="{y(e):.1f}" stroke="var(--grid)"/>'
                   f'<text x="{ml - 8}" y="{y(e) + 4:.1f}" text-anchor="end" font-size="11" class="t2">{e}</text>')
    for i, r in enumerate(RUNGS):
        out.append(f'<text x="{ml + (i + .5) * bw:.1f}" y="{height - mb + 18}" text-anchor="middle" '
                   f'font-size="12" font-weight="600">{r}</text>')
    out.append(f'<text x="{ml}" y="{height - 6}" font-size="11" class="t2">← cheaper rung, less effort</text>')
    groups = {}
    for p in points:
        groups.setdefault(p["rung"], []).append(p)
    for rung, ps in groups.items():
        step = min(56, bw / (len(ps) + .5))
        for i, p in enumerate(ps):
            cx = ml + (RUNGS.index(rung) + .5) * bw + (i - (len(ps) - 1) / 2) * step
            cy = y(p["effort"])
            if p["baseline"]:
                out.append(f'<rect x="{cx - 9:.1f}" y="{cy - 9:.1f}" width="18" height="18" fill="none" '
                           'stroke="var(--ink2)" stroke-dasharray="3 2"/>')
            if p["state"] == "insufficient":
                out.append(f'<path d="M{cx - 5:.1f},{cy - 5:.1f}L{cx + 5:.1f},{cy + 5:.1f}M{cx + 5:.1f},{cy - 5:.1f}'
                           f'L{cx - 5:.1f},{cy + 5:.1f}" stroke="var(--bad)" stroke-width="2.4"/>')
            else:
                fill = "var(--good)" if p["state"] == "sufficient" else "var(--panel)"
                out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{fill}" stroke="var(--good)" '
                           'stroke-width="2"/>')
            out.append(f'<text x="{cx:.1f}" y="{cy - 13 - (14 if i % 2 and step < 50 else 0):.1f}" '
                       f'text-anchor="middle" font-size="11.5">{_e(p["label"])}</text>')
    out.append("</svg></div>")
    return "".join(out)


LADDER_KEY = ('<p class="note">Filled: shown good enough. Ring: not yet tested. Cross: shown insufficient. '
              'Dashed square: the baseline, the cheapest conventional fix.</p>')


def _points(cands, label):
    return [{"rung": c["rung"], "effort": float(c["effort"]), "label": label(i, c), "state": _cand_state(c),
             "baseline": bool(c.get("conventional"))}
            for i, c in enumerate(cands) if c.get("rung") in RUNGS and isinstance(c.get("effort"), (int, float))]


def _problem_html(p, weights):
    sc = p.get("scores") or {}
    S = score(p, weights)
    broken = {}
    for t in p.get("transformations", []):
        for a in t.get("breaks", []):
            broken.setdefault(a, []).append(t.get("operator", "?"))
    h = [f'<details id="{_e(p["id"])}"{" open" if p.get("status") == "active" else ""}><summary>'
         f'{_e(p["id"])} {_e(p["title"])} {_chip(p.get("status"))}'
         + (f' <span class="note">S {S:g}</span>' if S is not None else "")
         + (f' <span class="chip">verdict: {_e(p["collapse"]["verdict"])}</span>' if p.get("collapse") else "")
         + "</summary>"]
    for key, name in (("phenomenon", "Phenomenon"), ("statement", "Statement"),
                      ("measurable_effect", "Measurable effect")):
        if p.get(key):
            h.append(f"<p><b>{name}:</b> {_e(p[key])}</p>")
    if p.get("parent") or p.get("origin"):
        h.append(f'<p class="note">origin {_e(p.get("origin", ""))}'
                 + (f' · from <a href="#{_e(p["parent"])}">{_e(p["parent"])}</a>' if p.get("parent") else "")
                 + "</p>")

    def card(title, items):
        if not items:
            return ""
        return f'<div class="card"><h3>{title}</h3><ul>' + "".join(f"<li>{x}</li>" for x in items) + "</ul></div>"

    hyps = [f'<b>{_e(x.get("id"))}</b> {_chip(x.get("status", "open"))} {_e(x.get("text"))}'
            + (f'<div class="note">Falsifier: {_e(x["falsifier"])}</div>' if x.get("falsifier") else "")
            + (f'<div class="note">{_e(x["note"])}</div>' if x.get("note") else "")
            for x in p.get("causal_hypotheses", [])]
    assumptions = [f'<b>{_e(a.get("id"))}</b> {_chip(a.get("kind", ""), "")} {_e(a.get("text"))}'
                   + ('<div class="note">verified' + ("" if a.get("holds") is None else
                                                      ", holds" if a.get("holds") else ", does not hold") + "</div>"
                      if a.get("verified") else "")
                   + (f'<div class="note">broken by {_e(", ".join(broken[a.get("id")]))}</div>'
                      if a.get("id") in broken else "")
                   for a in p.get("assumptions", [])]
    obs = [f'<b>{_e(o.get("id", ""))}</b> {_chip(o.get("source", ""))} {_e(o.get("text"))}'
           for o in p.get("observations", [])]
    cons = [f'<b>{_e(c.get("id"))}</b> {_chip(c.get("type", ""))} {_e(c.get("text"))}'
            for c in p.get("constraints", [])]
    h.append('<div class="cards">' + card("Causal hypotheses", hyps) + card("Assumptions", assumptions)
             + card("Observations", obs) + card("Constraints", cons) + "</div>")

    cands = p.get("candidates", [])
    if cands:
        h.append("<h3>Candidates on the simplicity ladder</h3>"
                 + ladder_svg(_points(cands, lambda i, c: f"#{i + 1}")) + LADDER_KEY)
        rows = "".join(
            f'<tr><td class="n">#{i + 1}</td><td>{_e(c.get("text"))}'
            + (' <span class="chip">baseline</span>' if c.get("conventional") else "")
            + (f'<div class="note">Why not lower: {_e(c["why_not_lower"])}</div>' if c.get("why_not_lower") else "")
            + (f'<div class="note">{_e(c["note"])}</div>' if c.get("note") else "")
            + f'</td><td>{_e(c.get("rung", ""))}</td><td class="n">{_e(c.get("effort", ""))}</td>'
            f'<td>{_chip(_cand_state(c), {"sufficient": "good", "insufficient": "bad"}.get(_cand_state(c), ""))}</td></tr>'
            for i, c in enumerate(cands))
        h.append('<div class="scroll"><table><tr><th></th><th>Candidate</th><th>Rung</th><th>Effort</th>'
                 f"<th>Good enough</th></tr>{rows}</table></div>")

    exps = p.get("experiments", [])
    if exps:
        rows = "".join(
            f'<tr><td class="mono">{_e(e.get("id"))}</td><td>{_e(e.get("question"))}'
            + "".join(f'<div class="note"><b>{_e(k)}</b> predicts: {_e(v)}</div>'
                      for k, v in (e.get("predictions") or {}).items())
            + f'</td><td class="opt">{_e(e.get("kind", ""))}<div class="note">{_e(e.get("cost", ""))}</div></td>'
            f'<td>{_chip(e.get("status", ""))}</td><td>{_e(e.get("result") or "")}'
            + "".join(f'<div class="note">Anomaly: {_e(a)}</div>' for a in e.get("anomalies") or [])
            + "</td></tr>" for e in exps)
        h.append('<h3>Experiments: predicted, then run</h3><div class="scroll"><table><tr><th></th>'
                 '<th>Question and predictions</th><th class="opt">Kind, cost</th><th>Status</th><th>Result</th>'
                 f"</tr>{rows}</table></div>")
    muts = [f'<b>{_e(t.get("operator"))}</b> breaks {_e(", ".join(t.get("breaks", [])))}: {_e(t.get("world"))}'
            + (f'<div class="note">{_e(t["question"])}</div>' if t.get("question") else "")
            for t in p.get("transformations", [])]
    cols = [f'<b>collision</b> {_e(c.get("conflict"))}'
            + (f'<div class="note">Construction: {_e(c["construction"])}</div>' if c.get("construction") else "")
            for c in p.get("collisions", [])]
    if muts or cols:
        h.append('<div class="cards">' + card("Mutations", muts) + card("Collisions", cols) + "</div>")
    if p.get("collapse"):
        h.append(f'<p><b>Collapse: {_e(p["collapse"].get("verdict"))}.</b> {_e(p["collapse"].get("note", ""))}</p>')
    if any(sc.get(k) is not None for k in SCORE_KEYS):
        h.append('<p class="note">' + " · ".join(f"{k} {sc[k]:g}" for k in SCORE_KEYS if sc.get(k) is not None)
                 + (f" · S {S:g}" if S is not None else "") + (f" · {_e(p['score_notes'])}" if p.get("score_notes")
                                                               else "") + "</p>")
    if p.get("history"):
        h.append('<p class="note">' + "<br>".join(f'{_e(x.get("date"))} {_e(x.get("event"))}'
                                                   for x in p["history"][-12:]) + "</p>")
    h.append("</details>")
    return "".join(h)


def render_html(garden):
    """The garden as one self-contained HTML page: no scripts, no outside resources."""
    meta = garden.meta()
    weights = {**DEFAULT_WEIGHTS, **meta.get("weights", {})}
    problems = ranked(garden.all(), weights)
    by_id = {p["id"]: p for p in problems}
    counts = {}
    for p in problems:
        counts[p.get("status")] = counts.get(p.get("status"), 0) + 1
    scores = [score(p, weights) for p in problems]
    top = max([abs(x) for x in scores if x is not None] or [1])
    title = f"ECLIPSE garden: {meta.get('title', '')}"
    out = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">', f"<title>{_e(title)}</title>",
           '<meta name="claude:search" content="' + _e(
               f"{title}. The problems an ECLIPSE run is evolving, ranked by score, with their lineage, the "
               "experiments waiting at the reality gate, and each problem's hypotheses, assumptions, experiments "
               "and candidate changes on a simplicity ladder. A research notebook overview.") + '">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; "
           "img-src data:\">", f"<style>{HTML_CSS}</style></head><body><main>",
           f'<div class="kicker">ECLIPSE garden</div><h1>{_e(meta.get("title", ""))}</h1>']
    if meta.get("description"):
        out.append(f'<p class="sub">{_e(meta["description"])}</p>')
    out.append('<p class="sub">' + ", ".join(f"{n} {_e(s)}" for s, n in counts.items()) +
               f". Generated by <span class=\"mono\">garden.py html</span> {_e(VERSION)} on {today()}; "
               "the JSON in problems/ is the source.</p>")

    w = weights
    rows = []
    for p, S in zip(problems, scores):
        sc = p.get("scores") or {}
        best, base = cheapest(p, False), cheapest(p, True)
        way = best or base
        bar = (f'<div class="bar" style="width:{max(0, S) / top * 100:.0f}%"></div>' if S is not None and S > 0
               else "")
        rows.append(
            f'<tr><td class="mono"><a href="#{_e(p["id"])}">{_e(p["id"])}</a></td><td>{_e(p["title"])}</td>'
            f'<td>{_chip(p.get("status"))}</td><td class="n">{"" if S is None else f"{S:g}"}</td>'
            f'<td class="opt" style="width:110px;vertical-align:middle">{bar}</td>'
            f'<td class="opt mono">' + " ".join(f"{k}{sc[k]:g}" for k in SCORE_KEYS if sc.get(k) is not None)
            + "</td><td>" + (f'{_e(way.get("rung"))}, effort {way["effort"]:g}'
                             + (" (baseline)" if way is base and not best else "") if way else "")
            + "</td></tr>")
    out.append(f'<section><h2>Problems, by score</h2><p class="sub">S = {w["V"]:g}V + {w["I"]:g}I + {w["D"]:g}D + '
               f'{w["F"]:g}F − {w["C"]:g}C − {w["E"]:g}E. Ties go to the cheaper test, then the cheaper '
               'way out. Open a problem below for its hypotheses, experiments and candidates.</p><div class="scroll">'
               '<table><tr><th>Id</th><th>Problem</th><th>Status</th><th class="n">S</th><th class="opt"></th>'
               '<th class="opt">Scores</th>'
               f'<th>Cheapest way out</th></tr>{"".join(rows)}</table></div></section>')

    live = [p for p in problems if p.get("status") in ("active", "dormant", "solved")]
    pts = []
    for p in live:
        for c, base in ((cheapest(p, False), False), (cheapest(p, True), True)):
            if c is not None:
                pts += _points([dict(c, conventional=base)], lambda i, c, pid=p["id"]: pid)
    if pts:
        out.append('<section><h2>Cheapest known ways out</h2><p class="sub">Per problem, the cheapest candidate not '
                   'yet shown insufficient, and the baseline it has to beat. Lower and further left is cheaper.</p>'
                   + ladder_svg(pts) + LADDER_KEY + "</section>")

    def tree(p, seen):
        if p["id"] in seen:
            return ""
        seen.add(p["id"])
        kids = "".join(tree(by_id[k], seen) for k in p.get("offspring", []) if k in by_id)
        return (f'<li><a href="#{_e(p["id"])}">{_e(p["id"])}</a> {_e(p["title"])} {_chip(p.get("status"))}'
                + (f' <span class="note">{_e(p.get("origin"))}</span>' if p.get("origin") not in (None, "intake")
                   else "") + (f"<ul>{kids}</ul>" if kids else "") + "</li>")
    seen = set()
    roots = [p for p in sorted(problems, key=lambda p: p["id"]) if not p.get("parent") or p["parent"] not in by_id]
    out.append('<section><h2>Lineage</h2><ul class="tree">' + "".join(tree(r, seen) for r in roots) + "</ul></section>")

    gate = [(p, e) for p in problems if p.get("status") == "active"
            for e in p.get("experiments", []) if e.get("status") in ("planned", "running")]
    if gate:
        out.append('<section><h2>Reality gate: experiments waiting to run</h2><div class="scroll"><table><tr>'
                   "<th>Experiment</th><th>Question</th><th>Discriminates</th><th>Cost</th></tr>"
                   + "".join(f'<tr><td class="mono"><a href="#{_e(p["id"])}">{_e(p["id"])}</a>/{_e(e.get("id"))}'
                             f'</td><td>{_e(e.get("question"))}</td><td>{_e(" vs ".join(e.get("discriminates", [])))}'
                             f'</td><td>{_e(e.get("cost", ""))}</td></tr>' for p, e in gate)
                   + "</table></div></section>")

    out.append("<section><h2>Problems</h2>" + "".join(_problem_html(p, weights) for p in problems) + "</section>")
    if garden.log_path.is_file():
        entries = [x[2:] for x in garden.log_path.read_text(encoding="utf-8").splitlines() if x.startswith("- ")]
        if entries:
            out.append('<section><h2>Recent log</h2><p class="note">' + "<br>".join(_e(x) for x in entries[-15:])
                       + "</p></section>")
    out.append("</main></body></html>\n")
    return "".join(out)

# ---------------------------------------------------------------- commands

def cmd_init(g, a):
    if g.exists():
        sys.exit(f"error: a garden already exists at {g.root}")
    g.problems_dir.mkdir(parents=True, exist_ok=True)
    g.save_meta({"title": a.title, "description": a.description or "",
                 "created": today(), "weights": DEFAULT_WEIGHTS})
    g.log_path.write_text(f"# Log: {a.title}\n\n", encoding="utf-8")
    g.append_log(f"garden created: {a.title}")
    render_report(g)
    print(f"created garden at {g.root}")


def cmd_new(g, a):
    pid = g.next_id()
    if a.parent:
        parent = g.load(a.parent)
        parent.setdefault("offspring", []).append(pid)
        parent.setdefault("history", []).append(
            {"date": today(), "event": f"offspring {pid} ({a.origin})"})
        g.save(parent)
    g.save(blank_problem(pid, a.title, a.phenomenon, a.parent, a.origin))
    g.append_log(f"{pid} created ({a.origin}): {a.title}")
    render_report(g)
    print(pid)


def cmd_log(g, a):
    p = g.load(a.id)
    p.setdefault("history", []).append({"date": today(), "event": a.event})
    g.save(p)
    g.append_log(f"{a.id}: {a.event}")
    render_report(g)


def cmd_status(g, a):
    if a.status not in STATUSES:
        sys.exit(f"error: status must be one of {STATUSES}")
    p = g.load(a.id)
    old = p.get("status")
    p["status"] = a.status
    p.setdefault("history", []).append(
        {"date": today(), "event": f"status {old} -> {a.status}" + (f": {a.reason}" if a.reason else "")})
    g.save(p)
    g.append_log(f"{a.id}: status {old} -> {a.status}" + (f" ({a.reason})" if a.reason else ""))
    render_report(g)


def cmd_show(g, a):
    print(json.dumps(g.load(a.id), indent=2, ensure_ascii=False))


def cmd_list(g, a):
    weights = {**DEFAULT_WEIGHTS, **g.meta().get("weights", {})}
    for p in ranked(g.all(), weights):
        if not a.all and p.get("status") != "active":
            continue
        S = score(p, weights)
        print(f"{p['id']}  S={'-' if S is None else S:<5}  {p['status']:<10} {p['title']}")


def cmd_tree(g, a):
    print("\n".join(lineage_lines(g.all())))


def schema_errors(garden):
    """Validate garden.json and problems/*.json against the JSON Schemas."""
    try:
        import jsonschema
    except ImportError:
        sys.exit("error: --schema needs the jsonschema package (pip install jsonschema)")
    errors = []
    pairs = [("garden.schema.json", garden.meta_path)] + [
        ("problem.schema.json", garden.problems_dir / f"{pid}.json") for pid in garden.ids()]
    validators = {}
    for schema_name, path in pairs:
        if schema_name not in validators:
            schema = json.loads((SCHEMA_DIR / schema_name).read_text(encoding="utf-8"))
            validators[schema_name] = jsonschema.Draft202012Validator(schema)
        data = json.loads(path.read_text(encoding="utf-8"))
        for err in validators[schema_name].iter_errors(data):
            loc = "/".join(str(x) for x in err.absolute_path) or "(root)"
            errors.append(f"{path.name}: schema: {loc}: {err.message}")
    return errors


def cmd_validate(g, a):
    errors, warnings = validate(g)
    if a.schema:
        errors += schema_errors(g)
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    sys.exit(1 if errors else 0)


def cmd_report(g, a):
    print(f"wrote {render_report(g)}")


def cmd_html(g, a):
    out = Path(a.output) if a.output else g.root / "garden.html"
    out.write_text(render_html(g), encoding="utf-8")
    print(f"wrote {out}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", action="version", version=f"garden.py {VERSION}")
    ap.add_argument("--garden", default=os.environ.get("ECLIPSE_GARDEN", "eclipse"),
                    help="garden directory (default: $ECLIPSE_GARDEN or ./eclipse)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="create a new garden")
    s.add_argument("--title", required=True)
    s.add_argument("--description")
    s.set_defaults(fn=cmd_init)

    s = sub.add_parser("new", help="create a problem object; prints its id")
    s.add_argument("--title", required=True)
    s.add_argument("--phenomenon", required=True)
    s.add_argument("--parent")
    s.add_argument("--origin", default="intake",
                   help="intake | mutation:<operator> | collision:<desc> | seed:<P-xxx/Ey>")
    s.set_defaults(fn=cmd_new)

    s = sub.add_parser("log", help="append an event to a problem's history")
    s.add_argument("id")
    s.add_argument("event")
    s.set_defaults(fn=cmd_log)

    s = sub.add_parser("status", help="change a problem's status")
    s.add_argument("id")
    s.add_argument("status", choices=STATUSES)
    s.add_argument("--reason")
    s.set_defaults(fn=cmd_status)

    s = sub.add_parser("show", help="print a problem object")
    s.add_argument("id")
    s.set_defaults(fn=cmd_show)

    s = sub.add_parser("list", help="ranked list of problems")
    s.add_argument("--all", action="store_true", help="include non-active problems")
    s.set_defaults(fn=cmd_list)

    sub.add_parser("tree", help="lineage tree").set_defaults(fn=cmd_tree)
    s = sub.add_parser("validate", help="check integrity and friction rules")
    s.add_argument("--schema", action="store_true",
                   help="also validate against the JSON Schemas (needs jsonschema)")
    s.set_defaults(fn=cmd_validate)
    sub.add_parser("report", help="regenerate population.md").set_defaults(fn=cmd_report)
    s = sub.add_parser("html", help="write a one-page HTML view of the garden (default: <garden>/garden.html)")
    s.add_argument("-o", "--output")
    s.set_defaults(fn=cmd_html)

    a = ap.parse_args(argv)
    g = Garden(a.garden)
    if a.cmd != "init" and not g.exists():
        sys.exit(f"error: no garden at {g.root} (run init, or pass --garden)")
    a.fn(g, a)


if __name__ == "__main__":
    main()
