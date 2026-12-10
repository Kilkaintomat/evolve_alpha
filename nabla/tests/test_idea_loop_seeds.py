"""Exercise the real two-round producer and the Nabla seed handoff offline."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents/skills"
LOOP = SKILLS / "idea-review/scripts/loop.py"
sys.path.insert(0, str(SKILLS / "evolution-prompt-builder/scripts"))
from idea_seeds import result_path, seed_manifest


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def write_loop(run, producer=LOOP, extra_cards=(), *, workspace=ROOT):
    def call(action, number):
        subprocess.run([sys.executable, "-X", "utf8", str(producer), action, str(run), str(number)],
                       cwd=workspace, check=True, stdout=subprocess.PIPE)

    def round_trip(n, cards, decisions):
        folder = run / f"round-{n}"
        ideas = folder / "ideas.json"
        dump(ideas, {"question": "Compare stock signals", "source_gaps": [], "ideas": cards})
        call("freeze", n)
        reviews = []
        for idea, (decision, revise) in zip(cards, decisions):
            row = {"id": idea["id"], "decision": decision, "checks": ["timing"], "reason": "fixture review"}
            if decision == "test":
                row["test_plan"] = dict(data="close", freeze="before simulation", baseline="raw return",
                                        execution_costs="fixed", metric="RankIC", pass_fail="positive RankIC")
            if revise:
                row["revision_request"] = dict(source="S", locator="1", action="specify lookback")
            reviews.append(row)
        dump(folder / "review.json", {"ideas_sha256": hashlib.sha256(ideas.read_bytes()).hexdigest(), "reviews": reviews})
        call("next", n)

    run.mkdir()
    (run / "source.md").write_text("S: synthetic worked example", encoding="utf-8")
    def idea(ident):
        return dict(id=ident, title="price change", mechanism="momentum", signal="rank the last price change",
                    prior_test="none", difference="lookback", target="subsequent return", baseline="raw return",
                    execution_costs="fixed", falsifier="nonpositive RankIC",
                    evidence=[dict(source="S", locator="1", observation="synthetic")])
    cards = [idea(key) for key in ("text", "revise", "no", "wait")]
    decisions = [("test", False), ("defer", True), ("reject", False), ("defer", False)]
    for ident, signal in extra_cards:
        cards.append(dict(idea(ident), signal=signal))
        decisions.append(("test", False))
    round_trip(1, cards, decisions)
    revised = dict(cards[1], signal={"expression": "RANK(DELTA(close, 3))"},
                   revision=dict(status="updated", source="S", locator="1", change="specified lookback"))
    round_trip(2, [revised], [("test", False)])
    return run / "result.json"


class IdeaLoopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.result = write_loop(self.root / "цикл")
        self.out = self.root / "parents"

    def test_last_review_wins_and_text_needs_implementation(self):
        self.assertEqual(result_path(self.result.parent), self.result)
        with self.assertRaisesRegex(ValueError, "seed-plan"):
            seed_manifest(self.result, self.out, [], {}, None)
        plan = json.loads((self.out / "seed-plan.json").read_bytes())
        self.assertTrue(plan["idea_loop"]["round_files_verified"])
        self.assertEqual([(card["id"], card["round"]) for card in plan["cards"]], [("text", 1), ("revise", 2)])
        self.assertEqual(plan["cards"][1]["signal"]["expression"], "RANK(DELTA(close, 3))")
        for card in plan["cards"]:
            (self.out / card["program_file"]).write_text(f"# {card['id']}\ndef entrypoint(panel): return panel.close\n")
        pool = seed_manifest(self.result, self.out, [], {}, None)
        parents = json.loads(pool.read_bytes())["parents"]
        for parent in parents:
            self.assertEqual(parent["program_sha256"], hashlib.sha256((pool.parent / parent["program_file"]).read_bytes()).hexdigest())
        self.assertEqual(pool, seed_manifest(self.result, self.out, [], {}, None))

    def test_rejects_tampered_result_and_excluded_ids(self):
        with self.assertRaisesRegex(ValueError, "test"):
            seed_manifest(self.result, self.out, ["no"], {}, None)
        result = json.loads(self.result.read_bytes())
        result["entries"]["no"]["review"] = dict(result["entries"]["text"]["review"], id="no")
        dump(self.result, result)
        with self.assertRaisesRegex(ValueError, "расходится"):
            seed_manifest(self.result, self.out, [], {}, None)
        with self.assertRaisesRegex(ValueError, "завершённого"):
            result_path(self.result.parent / "round-1/ideas.json")

    @unittest.skipUnless(os.environ.get("NABLA_EVOLVE_ROOT"), "requires the paired engine")
    def test_compiles_only_the_selected_final_formula(self):
        engine = Path(os.environ["NABLA_EVOLVE_ROOT"])
        pool = seed_manifest(self.result, self.out, ["revise"], {}, engine)
        parent, = json.loads(pool.read_bytes())["parents"]
        self.assertEqual((parent["round"], parent["source_ref"]), (2, "idea.signal.expression"))
        self.assertIn("RANK(DELTA(close, 3))", (pool.parent / parent["program_file"]).read_text())

    def test_exported_result_and_external_program(self):
        result = self.root / "export/result.json"
        result.parent.mkdir()
        shutil.copyfile(self.result, result)
        code = self.root / "baseline.py"
        code.write_text("def entrypoint(panel): return panel.close\n")
        pool = seed_manifest(result, self.out, ["text"], {"text": code}, None)
        record = json.loads(pool.read_bytes())
        self.assertFalse(record["idea_loop"]["round_files_verified"])
        parent, = record["parents"]
        self.assertEqual((pool.parent / parent["program_file"]).read_bytes(), code.read_bytes())
        self.assertEqual(parent["source_ref"], str(code))


if __name__ == "__main__":
    unittest.main()
