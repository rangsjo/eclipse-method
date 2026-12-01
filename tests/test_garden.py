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

    def load(self, pid):
        return json.loads((Path(self.g) / "problems" / f"{pid}.json").read_text(encoding="utf-8"))

    def save(self, p):
        (Path(self.g) / "problems" / f"{p['id']}.json").write_text(
            json.dumps(p, indent=2, ensure_ascii=False), encoding="utf-8")

    def fill(self, pid, scores):
        """Give a problem a minimal, rule-abiding model."""
        p = self.load(pid)
        p["causal_hypotheses"] = [
            {"id": "H1", "text": "a", "status": "open", "falsifier": "x"},
            {"id": "H2", "text": "b", "status": "open", "falsifier": "y"}]
        p["assumptions"] = [{"id": "A1", "text": "z", "verified": False, "kind": "technical"}]
        p["conventional_solutions"] = ["the obvious fix"]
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
        for section in ("## Population", "## Lineage", "## Reality gate"):
            self.assertIn(section, report)


class TestRanking(GardenTestCase):
    def test_rank_by_score_then_cost(self):
        for name in ("low", "high", "tie-expensive", "tie-cheap"):
            self.new(name)
        self.fill("P-001", {"V": 1, "I": 1, "D": 1, "F": 1, "C": 1})   # S=3
        self.fill("P-002", {"V": 5, "I": 5, "D": 5, "F": 5, "C": 0})   # S=20
        self.fill("P-003", {"V": 4, "I": 4, "D": 3, "F": 4, "C": 3})   # S=12
        self.fill("P-004", {"V": 4, "I": 4, "D": 2, "F": 3, "C": 1})   # S=12, cheaper
        code, out = run("--garden", self.g, "list")
        order = [line.split()[0] for line in out.strip().splitlines()]
        self.assertEqual(order, ["P-002", "P-004", "P-003", "P-001"])

    def test_weights_from_garden_json(self):
        self.new("a")
        self.new("b")
        self.fill("P-001", {"V": 5, "I": 0, "D": 0, "F": 0, "C": 0})
        self.fill("P-002", {"V": 0, "I": 4, "D": 0, "F": 0, "C": 0})
        meta_path = Path(self.g) / "garden.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["weights"]["I"] = 2.0
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        code, out = run("--garden", self.g, "list")
        self.assertTrue(out.startswith("P-002"))


class TestValidation(GardenTestCase):
    def test_clean_problem_passes(self):
        self.new("root")
        self.fill("P-001", {"V": 3, "I": 3, "D": 3, "F": 3, "C": 1})
        code, out = run("--garden", self.g, "validate")
        self.assertEqual(code, 0, out)
        self.assertIn("0 error(s), 0 warning(s)", out)

    def test_fresh_problem_warns_but_conforms(self):
        self.new("root")
        code, out = run("--garden", self.g, "validate")
        self.assertEqual(code, 0)
        self.assertIn("fewer than 2 competing hypotheses", out)
        self.assertIn("conventional_solutions", out)

    def test_errors_are_caught(self):
        self.new("root")
        self.fill("P-001", {"V": 3, "I": 3, "D": 3, "F": 3, "C": 1})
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

    def test_example_experiments_run(self):
        for script in sorted((ROOT / "examples").glob("*/experiments/*.py")):
            with self.subTest(script=script.name):
                import subprocess
                res = subprocess.run([sys.executable, "-I", str(script)], capture_output=True, text=True, timeout=120)
                self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == "__main__":
    unittest.main()
