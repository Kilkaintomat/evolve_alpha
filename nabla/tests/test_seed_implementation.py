"""Contract regressions for the three-seed handoff; use the actual loop and paired engine."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_idea_loop_seeds import ROOT, SKILLS, write_loop

IMPLEMENT = SKILLS / "seed-implement/scripts/implement.py"


@unittest.skipUnless(os.environ.get("NABLA_EVOLVE_ROOT"), "requires the paired engine")
class SeedImplementationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "Черновики"
        self.env = dict(os.environ, PYTHONUTF8="1")

    def implement(self, *args):
        return subprocess.run([sys.executable, "-X", "utf8", str(IMPLEMENT), *map(str, args), "--out", str(self.folder)],
                              env=self.env, cwd=self.root, capture_output=True, text=True, encoding="utf-8")

    def test_text_drafts_and_revised_formula_form_one_pool(self):
        result = write_loop(self.root / "requested", extra_cards=[
            ("body", "Subtract open from close and divide by open"), ("unused", "Outside first three")])
        first = self.implement("--loop", result)
        self.assertNotEqual(first.returncode, 0)
        self.assertIn("seed-plan.json", first.stderr)
        self.assertFalse(list(self.folder.rglob("pool.json")))
        plan = json.loads((self.folder / "seed-plan.json").read_bytes())
        self.assertEqual([(c["id"], c["round"]) for c in plan["cards"]], [("text", 1), ("revise", 2), ("body", 1)])
        stock = ROOT / "experiments/demo/alpha158-seeds"
        (self.folder / "seed_0001.py").write_text(
            "def entrypoint(panel):\n    close = panel['close'].unstack('secid')\n    return close.diff().rank(axis=1, pct=True)\n")
        (self.folder / "seed_0003.py").write_bytes((stock / "KMID.py").read_bytes())
        ready = self.implement("--loop", result)
        self.assertEqual(ready.returncode, 0, ready.stderr)
        path = Path(ready.stdout.strip())
        manifest = json.loads(path.read_bytes())
        self.assertEqual([p["id"] for p in manifest["parents"]], ["text", "revise", "body"])
        self.assertEqual(len(list(path.parent.glob("*.py"))), 3)
        self.assertIn("RANK(DELTA(close, 3))", (path.parent / "seed_0002.py").read_text())
        self.assertEqual(self.implement("--loop", result).stdout, ready.stdout)

    def test_identical_programs_do_not_publish_a_three_seed_pool(self):
        spec = self.root / "three.json"
        spec.write_text(json.dumps([{"id": str(i), "signal": {"expression": "RANK(close)"}} for i in range(3)]))
        run = self.implement("--ideas", spec)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("идентичные", run.stderr)
        self.assertFalse(list(self.folder.rglob("pool.json")))

    @unittest.skipUnless(os.environ.get("NABLA_TEST_PANEL"), "requires a synthetic TRAIN panel")
    def test_partial_scoring_reports_rejected_idea_and_fails(self):
        example = ROOT / "experiments/demo/alpha158-seeds"
        doc = json.loads((example / "pool.json").read_bytes())
        for parent in doc["parents"]:
            data = (example / parent["program_file"]).read_bytes()
            if parent["id"] == "ROC5":
                data = b"def entrypoint(panel):\n    return panel['close'].unstack('secid').shift(-1)\n"
            (self.root / parent["program_file"]).write_bytes(data)
            parent["program_sha256"] = hashlib.sha256(data).hexdigest()
        pool = self.root / "pool.json"
        pool.write_text(json.dumps(doc), encoding="utf-8")
        command = [sys.executable, "-X", "utf8", str(SKILLS / "seed-run/scripts/check.py"),
                   "--pool", str(pool), "--panel", os.environ["NABLA_TEST_PANEL"], "--out", str(self.folder)]
        run = subprocess.run(command, env=self.env, cwd=self.root, capture_output=True, encoding="utf-8")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("ROC5: rejected", run.stdout)
        self.assertIn("TRAIN: 2/3", run.stdout)
        summary = json.loads((self.folder / "run/summary.json").read_bytes())
        self.assertEqual(summary["mutations_attempted"], 0)

    def test_export_requires_three_and_keeps_unreviewed_input_separate(self):
        spec = self.root / "ideas.json"
        spec.write_text(json.dumps([{"id": "one", "signal": "RANK(close)"}]))
        self.assertNotEqual(self.implement("--ideas", spec).returncode, 0)
        spec.write_text(json.dumps({"question": "draft", "ideas": []}))
        self.assertIn("--loop", self.implement("--ideas", spec).stderr)
        self.assertFalse(self.folder.exists())


if __name__ == "__main__":
    unittest.main()
