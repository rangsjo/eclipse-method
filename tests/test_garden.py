"""Tests for garden.py and the example gardens. Run: python3 -m unittest discover -s tests -v"""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins" / "eclipse" / "skills" / "eclipse"
sys.path.insert(0, str(SKILL / "scripts"))

import garden  # noqa: E402

try:
    import jsonschema  # noqa: F401
    HAVE_JSONSCHEMA = True
except ImportError:
    HAVE_JSONSCHEMA = False


def run(*argv):
    """Run garden.main; return (exit_code, stdout)."""
    out = io.StringIO()
    code = 0
    with contextlib.redirect_stdout(out):
        try:
            garden.main(list(argv))
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    return code, out.getvalue()


class GardenTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.g = str(self.tmp / "eclipse")
        code, _ = run("--garden", self.g, "init", "--title", "Test garden")
        self.assertEqual(code, 0)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def new(self, title, parent=None, origin="intake"):
        argv = ["--garden", self.g, "new", "--title", title, "--phenomenon", f"{title} happens"]
        if parent:
            argv += ["--parent", parent, "--origin", origin]
        code, out = run(*argv)
        self.assertEqual(code, 0)
        return out.strip()

    def list_ids(self):
        code, out = run("--garden", self.g, "list")
        return [line.split()[0] for line in out.strip().splitlines()]

    def load(self, pid):
        return json.loads((Path(self.g) / "problems" / f"{pid}.json").read_text(encoding="utf-8"))

    def save(self, p):
        (Path(self.g) / "problems" / f"{p['id']}.json").write_text(
            json.dumps(p, indent=2, ensure_ascii=False), encoding="utf-8")

    def fill(self, pid, scores):
        """Give a problem a minimal, rule-abiding model. The baseline's effort
        matches scores["E"], so validate has nothing to say about E."""
        p = self.load(pid)
        p["causal_hypotheses"] = [
            {"id": "H1", "text": "a", "status": "open", "falsifier": "x"},
            {"id": "H2", "text": "b", "status": "open", "falsifier": "y"}]
        p["assumptions"] = [{"id": "A1", "text": "z", "verified": False, "kind": "technical"}]
        p["conventional_solutions"] = ["the obvious fix"]
        p["candidates"] = [{"text": "the obvious fix", "rung": "reconfigure",
                            "effort": scores.get("E", 3), "conventional": True, "good_enough": None}]
        p["transformations"] = [{"operator": "inversion", "world": "w", "breaks": ["A1"], "question": "q?"}]
        p["experiments"] = [{"id": "E1", "kind": "calculation", "question": "q", "discriminates": ["H1", "H2"],
                             "predictions": {"H1": "p1", "H2": "p2"}, "cost": "1 h", "status": "planned",
                             "result": None, "anomalies": []}]
        p["scores"] = scores
        self.save(p)


class TestLifecycle(GardenTestCase):
    def test_ids_and_lineage(self):
        self.assertEqual(self.new("root"), "P-001")
        self.assertEqual(self.new("child", parent="P-001", origin="collision:a x b"), "P-002")
        self.assertEqual(self.load("P-001")["offspring"], ["P-002"])
        self.assertEqual(self.load("P-002")["parent"], "P-001")
        code, out = run("--garden", self.g, "tree")
        self.assertIn("└── P-002 child", out)

    def test_init_refuses_existing_garden(self):
        code, _ = run("--garden", self.g, "init", "--title", "again")
        self.assertNotEqual(code, 0)

    def test_status_and_log_are_recorded(self):
        self.new("root")
        run("--garden", self.g, "status", "P-001", "dormant", "--reason", "parked")
        run("--garden", self.g, "log", "P-001", "something happened")
        events = [h["event"] for h in self.load("P-001")["history"]]
        self.assertIn("status active -> dormant: parked", events)
        self.assertIn("something happened", events)
        self.assertIn("something happened", (Path(self.g) / "log.md").read_text(encoding="utf-8"))

    def test_report_sections(self):
        self.new("root")
        report = (Path(self.g) / "population.md").read_text(encoding="utf-8")
        for section in ("## Population", "## Cheapest known way out", "## Lineage",
                        "## Reality gate"):
            self.assertIn(section, report)


class TestHtml(GardenTestCase):
    def test_html_page_shows_the_garden_and_escapes_its_text(self):
        self.new("root")
        self.new("child <script>alert(1)</script>", parent="P-001", origin="mutation:inversion")
        self.fill("P-002", {"V": 3, "I": 2, "D": 1, "F": 2, "C": 1, "E": 1})
        p = self.load("P-002")
        p["candidates"].append({"text": "delete the cache", "rung": "remove", "effort": 0.5,
                                "conventional": False, "good_enough": True})
        self.save(p)
        out = self.tmp / "page.html"
        code, stdout = run("--garden", self.g, "html", "-o", str(out))
        self.assertEqual(code, 0)
        page = out.read_text(encoding="utf-8")
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertNotIn("<script", page)                 # no scripts at all, and titles stay text
        self.assertIn("child &lt;script&gt;", page)
        self.assertNotIn("http", page.split("<body", 1)[0].replace("http-equiv", ""))   # nothing loaded from outside
        for text in ('id="P-001"', 'id="P-002"', "Problems, by score", "Cheapest known ways out", "Lineage",
                     "Reality gate", "Candidates on the simplicity ladder", "delete the cache", "<svg"):
            self.assertIn(text, page)
        code, _ = run("--garden", self.g, "html")
        self.assertTrue((Path(self.g) / "garden.html").is_file())


class TestRanking(GardenTestCase):
    def test_rank_by_score_then_cost(self):
        for name in ("low", "high", "tie-expensive", "tie-cheap"):
            self.new(name)
        self.fill("P-001", {"V": 1, "I": 1, "D": 1, "F": 1, "C": 1, "E": 0})   # S=3
        self.fill("P-002", {"V": 5, "I": 5, "D": 5, "F": 5, "C": 0, "E": 0})   # S=20
        self.fill("P-003", {"V": 4, "I": 4, "D": 3, "F": 4, "C": 3, "E": 0})   # S=12
        self.fill("P-004", {"V": 4, "I": 4, "D": 2, "F": 3, "C": 1, "E": 0})   # S=12, cheaper
        self.assertEqual(self.list_ids(), ["P-002", "P-004", "P-003", "P-001"])

    def test_effort_to_apply_is_subtracted(self):
        self.new("needs a new subsystem")
        self.new("a setting would do")
        self.fill("P-001", {"V": 5, "I": 4, "D": 4, "F": 4, "C": 1, "E": 5})   # S=11
        self.fill("P-002", {"V": 4, "I": 4, "D": 2, "F": 4, "C": 1, "E": 0})   # S=13
        code, out = run("--garden", self.g, "list")
        self.assertEqual(self.list_ids(), ["P-002", "P-001"])
        self.assertIn("S=13", out)
        self.assertIn("S=11", out)

    def test_tie_on_score_and_cost_goes_to_lower_effort(self):
        self.new("costly way out")
        self.new("cheap way out")
        self.fill("P-001", {"V": 5, "I": 4, "D": 3, "F": 4, "C": 1, "E": 2})   # S=13
        self.fill("P-002", {"V": 4, "I": 4, "D": 3, "F": 4, "C": 1, "E": 1})   # S=13
        self.assertEqual(self.list_ids(), ["P-002", "P-001"])

    def test_scores_from_before_0_2_still_rank(self):
        self.new("old")
        self.new("new")
        self.fill("P-001", {"V": 5, "I": 5, "D": 5, "F": 5, "C": 0})            # no E: S=20
        self.fill("P-002", {"V": 1, "I": 1, "D": 1, "F": 1, "C": 0, "E": 0})    # S=4
        self.assertEqual(self.list_ids(), ["P-001", "P-002"])
        code, out = run("--garden", self.g, "validate")
        self.assertEqual(code, 0)
        self.assertIn("P-001: scores have no E", out)
        self.assertNotIn("P-001: not fully scored", out)

    def test_weights_from_garden_json(self):
        self.new("a")
        self.new("b")
        self.fill("P-001", {"V": 5, "I": 0, "D": 0, "F": 0, "C": 0, "E": 0})
        self.fill("P-002", {"V": 0, "I": 4, "D": 0, "F": 0, "C": 0, "E": 0})
        meta_path = Path(self.g) / "garden.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["weights"]["I"] = 2.0
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        code, out = run("--garden", self.g, "list")
        self.assertTrue(out.startswith("P-002"))


class TestValidation(GardenTestCase):
    def test_clean_problem_passes(self):
        self.new("root")
        self.fill("P-001", {"V": 3, "I": 3, "D": 3, "F": 3, "C": 1, "E": 1})
        code, out = run("--garden", self.g, "validate")
        self.assertEqual(code, 0, out)
        self.assertIn("0 error(s), 0 warning(s)", out)

    def test_fresh_problem_warns_but_conforms(self):
        self.new("root")
        code, out = run("--garden", self.g, "validate")
        self.assertEqual(code, 0)
        self.assertIn("fewer than 2 competing hypotheses", out)
        self.assertIn("conventional_solutions", out)
        self.assertIn("no baseline", out)

    def test_errors_are_caught(self):
        self.new("root")
        self.fill("P-001", {"V": 3, "I": 3, "D": 3, "F": 3, "C": 1, "E": 1})
        p = self.load("P-001")
        p["transformations"][0]["breaks"] = ["A9"]
        p["experiments"][0]["discriminates"] = ["H1", "H7"]
        p["experiments"].append({"id": "E2", "kind": "measurement", "question": "q", "discriminates": ["H1", "H2"],
                                 "predictions": {"H1": "a", "H2": "b"}, "cost": "c", "status": "done",
                                 "result": None, "anomalies": []})
        p["assumptions"][0]["holds"] = True
        p["scores"]["V"] = 9
        self.save(p)
        code, out = run("--garden", self.g, "validate")
        self.assertEqual(code, 1)
        for msg in ("unknown assumption A9", "unknown hypothesis H7", "no prediction for H7",
                    "E2 is done but has no result", "has 'holds' but is not verified", "score V=9"):
            self.assertIn(msg, out)

    def test_candidate_rules(self):
        self.new("root")
        self.fill("P-001", {"V": 3, "I": 3, "D": 3, "F": 3, "C": 1, "E": 2})
        p = self.load("P-001")
        p["candidates"] = [
            {"text": "obvious", "rung": "reconfigure", "effort": 1, "conventional": True, "good_enough": True},
            {"text": "new box", "rung": "add", "effort": 3, "conventional": False, "good_enough": None},
            {"text": "odd rung", "rung": "buy", "effort": 7, "conventional": False, "good_enough": "maybe"},
        ]
        self.save(p)
        code, out = run("--garden", self.g, "validate")
        self.assertEqual(code, 1)
        for msg in ("rung 'buy' not in", "effort=7 must be 0-5", "good_enough must be true, false or null",
                    "'new box' is rung 'add' but has no why_not_lower",
                    "is marked good enough, yet the problem is still active",
                    "E=2, but the cheapest candidate not shown insufficient has effort 1"):
            self.assertIn(msg, out)

    def test_insufficient_candidates_do_not_count(self):
        self.new("root")
        self.fill("P-001", {"V": 3, "I": 3, "D": 3, "F": 3, "C": 1, "E": 3})
        p = self.load("P-001")
        p["candidates"] = [
            {"text": "obvious", "rung": "reconfigure", "effort": 1, "conventional": True, "good_enough": False},
            {"text": "fallback", "rung": "add", "effort": 3, "conventional": True, "good_enough": None,
             "why_not_lower": "the setting was tried (E1)"},
            {"text": "reframe", "rung": "remove", "effort": 0, "conventional": False, "good_enough": False},
            {"text": "costly", "rung": "build", "effort": 4, "conventional": False, "good_enough": None,
             "why_not_lower": "nothing to remove or reuse"},
        ]
        self.save(p)
        code, out = run("--garden", self.g, "validate")
        self.assertEqual(code, 0, out)
        self.assertIn("0 warning(s)", out)
        run("--garden", self.g, "report")
        report = (Path(self.g) / "population.md").read_text(encoding="utf-8")
        self.assertIn("| P-001 | costly (build, effort 4) | fallback (add, effort 3) | **no** |", report)

    def test_abandoned_without_verdict_warns(self):
        self.new("root")
        run("--garden", self.g, "status", "P-001", "abandoned")
        code, out = run("--garden", self.g, "validate")
        self.assertIn("no collapse verdict", out)

    @unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema not installed")
    def test_schema_rejects_bad_enum(self):
        self.new("root")
        p = self.load("P-001")
        p["observations"] = [{"id": "O1", "text": "t", "source": "rumour"}]
        self.save(p)
        code, out = run("--garden", self.g, "validate", "--schema")
        self.assertEqual(code, 1)
        self.assertIn("schema: observations/0/source", out)

    @unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema not installed")
    def test_schema_rejects_bad_candidate(self):
        self.new("root")
        p = self.load("P-001")
        p["candidates"] = [{"text": "x", "rung": "purchase", "effort": 1, "conventional": True}]
        self.save(p)
        code, out = run("--garden", self.g, "validate", "--schema")
        self.assertEqual(code, 1)
        self.assertIn("schema: candidates/0", out)


class TestExamples(unittest.TestCase):
    def gardens(self):
        found = sorted(p.parent for p in (ROOT / "examples").glob("*/garden.json"))
        self.assertTrue(found, "no example gardens found")
        return found

    def test_examples_conform(self):
        for g in self.gardens():
            argv = ["--garden", str(g), "validate"] + (["--schema"] if HAVE_JSONSCHEMA else [])
            code, out = run(*argv)
            with self.subTest(garden=g.name):
                self.assertEqual(code, 0, out)
                self.assertIn("0 error(s)", out)

    def test_examples_render_as_html(self):
        for g in self.gardens():
            with self.subTest(garden=g.name):
                page = garden.render_html(garden.Garden(g))
                for pid in garden.Garden(g).ids():
                    self.assertIn(f'id="{pid}"', page)

    def test_example_experiments_run(self):
        for script in sorted((ROOT / "examples").glob("*/experiments/*.py")):
            with self.subTest(script=script.name):
                import subprocess
                res = subprocess.run([sys.executable, "-I", str(script)], capture_output=True, text=True, timeout=120)
                self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == "__main__":
    unittest.main()
