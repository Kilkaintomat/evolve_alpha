import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from alpha_factory.target_shares import COLUMNS, schedule, simulate

DEMO = ROOT / "experiments/demo"
CONFIG = json.loads((DEMO / "sber-ewma.json").read_text())
bars_fixture = runpy.run_path(str(DEMO / "prepare_sber_bars.py"))["bars"]
ewma = runpy.run_path(str(ROOT / "strategies/target-shares/sber_ewma.py"))["generate"]


class ShareTargetTests(unittest.TestCase):
    def setUp(self):
        self.bars = bars_fixture().iloc[:4].assign(close=[100., 100., 101., 102.], volume=[1000, 400, 600, 1000])
        self.times = self.bars.bar_end.tolist()

    def signals(self, *packets):
        return pd.DataFrame([(name, self.times[start], self.times[end], "SBER", qty)
                             for name, start, end, qty in packets], columns=COLUMNS)

    def test_manual_account_duplicate_delivery_and_next_bar(self):
        signals = self.signals(("enter", 0, 3, 100), ("exit", 2, 3, 0), ("enter", 0, 3, 100))
        result = simulate(self.bars, signals, CONFIG)
        fills = result["fills"]
        self.assertEqual(fills.decision_id.tolist(), ["enter", "enter", "exit"])
        self.assertEqual(fills.shares.tolist(), [40, 60, -100])
        self.assertEqual(fills.bar_end.tolist(), self.times[1:])
        self.assertEqual(result["account"].cash.round(2).tolist(), [100000, 95996, 89929.94, 100119.74])
        self.assertEqual(result["positions"].shares.tolist(), [0, 40, 100, 0])
        self.assertAlmostEqual(fills.fee.sum(), 20.26)
        self.assertEqual((fills.price * fills.shares.abs()).sum(), 20260)

    def test_expiry_zero_volume_and_session_close(self):
        signals = self.signals(("entry", 0, 2, 100))
        b = self.bars.assign(volume=[1000, 0, 600, 1000])
        result = simulate(b, signals, CONFIG)
        self.assertEqual(result["fills"].shares.tolist(), [60])
        self.assertEqual(result["decisions"].status.tolist(), ["expired"])
        self.assertEqual(result["positions"].target_shares.tolist(), [100, 100, 60, 60])
        config = dict(CONFIG, sessions=[{"open": self.times[0], "close": self.times[1]}])
        self.assertTrue(simulate(b, signals, config)["fills"].empty)

    def test_replace_partial_target_and_short(self):
        signals = self.signals(("long", 0, 3, 100), ("short", 1, 3, -20))
        r = simulate(self.bars, signals, CONFIG)
        self.assertEqual(r["fills"].shares.tolist(), [40, -60])
        self.assertEqual(r["decisions"].status.tolist(), ["replaced", "filled"])
        self.assertEqual(r["positions"].shares.iloc[-1], -20)

    def test_independent_pair_lifecycle_on_shared_cash(self):
        pair_bars = runpy.run_path(str(DEMO / "prepare_target_bars.py"))["prepare"](None, independent_legs=True)
        generate = runpy.run_path(str(ROOT / "strategies/target-shares/pair_ratio.py"))["generate"]
        cfg = json.loads((DEMO / "pair-independent-shares.json").read_text())
        symbols = list(cfg["lot_sizes"])
        signals = generate(pair_bars, symbols, cfg["parameters"])
        self.assertEqual(signals.target_shares.tolist(), [100, -200, 0, 0])
        for when in sorted(pair_bars.bar_end.unique()):
            prefix = pair_bars[pair_bars.bar_end <= when]
            pd.testing.assert_frame_equal(generate(prefix, symbols, cfg["parameters"]), signals[signals.decision_at <= when])
        result = simulate(pair_bars, signals, cfg)
        actual = result["positions"].pivot(index="as_of", columns="symbol", values="shares")[symbols]
        targets = result["positions"].pivot(index="as_of", columns="symbol", values="target_shares")[symbols]
        self.assertEqual(actual.values.tolist(), [[0, 0], [40, 0], [60, -50], [0, -50], [0, 0]])
        self.assertEqual((targets - actual).values.tolist(), [[100, -200], [60, -200], [-60, 50], [0, 50], [0, 0]])
        self.assertEqual(result["account"].cash.round(2).tolist(), [100000, 96036.04, 96531.54, 102585.48, 100032.93])
        self.assertEqual(result["account"].equity.round(2).tolist(), [100000, 99996.04, 100031.54, 100085.48, 100032.93])
        entry, exit_id = signals.decision_id.unique()
        self.assertEqual(result["fills"].decision_id.tolist(), [entry, entry, entry, exit_id, exit_id])
        self.assertEqual(result["decisions"].status.tolist(), ["replaced", "filled"])
        self.assertAlmostEqual(result["fills"].fee.sum(), 17.07)

    def test_reject_incompatible_snapshots(self):
        s = self.signals(("entry", 0, 3, 100))
        self.assertEqual(schedule(s, CONFIG["lot_sizes"]),
                         schedule(s.astype({"target_shares": "Int64"}), CONFIG["lot_sizes"]))
        for bad in (s.assign(target_shares=11), s.assign(target_shares=10.), s.assign(symbol="OTHER"),
                    s.assign(decision_id=""), pd.concat([s, s.assign(target_shares=20)]),
                    pd.concat([s, s.assign(decision_id="distinct")]), s.assign(valid_until=self.times[0] - pd.Timedelta("1min"))):
            with self.subTest(bad=bad.to_dict()), self.assertRaises(ValueError):
                schedule(bad, CONFIG["lot_sizes"])

    def test_ewma_rules_are_causal_and_empty_schedule_is_valid(self):
        bars = bars_fixture()
        generate = lambda b: ewma(b, ["SBER"], CONFIG["parameters"])
        signals = generate(bars)
        self.assertEqual(signals.target_shares.tolist(), [100, 0])
        self.assertEqual(signals.decision_at.tolist(), bars.bar_end.iloc[[3, 6]].tolist())
        for i in range(1, len(bars)):
            cutoff = bars.bar_end.iloc[i - 1]
            pd.testing.assert_frame_equal(generate(bars.iloc[:i]), signals[signals.decision_at <= cutoff])
        flat = generate(bars.assign(close=100.))
        result = simulate(bars, flat, CONFIG)
        self.assertTrue(result["fills"].empty)
        self.assertTrue(result["decisions"].empty)
        self.assertTrue((result["account"].cash == 100000).all())

    def test_cli_replay_without_strategy_and_modified_bundle_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bars = root / "bars.parquet"
            bars_fixture().to_parquet(bars, index=False)
            def cli(operation, *args, success=True):
                r = subprocess.run([sys.executable, ROOT / "scripts/af.py", "target-shares", operation,
                                    "--bars", bars, *args], cwd=tmp, text=True, capture_output=True)
                self.assertEqual(r.returncode == 0, success, r.stderr)
            bundle = root / "signals"
            cli("generate", "--output", bundle)
            (bundle / "candidate.py").unlink()
            for out in ("run", "replay"):
                cli("evaluate", "--bundle", bundle, "--output", root / out)
            for item in (root / "run").iterdir():
                self.assertEqual(item.read_bytes(), (root / "replay" / item.name).read_bytes(), item.name)
            metrics = json.loads((root / "run/performance.json").read_text())
            self.assertAlmostEqual(metrics["net_pnl"], -550.19)
            self.assertEqual(metrics["fills"], 4)
            with (bundle / "signals.parquet").open("ab") as stream:
                stream.write(b"changed")
            cli("evaluate", "--bundle", bundle, "--output", root / "failed", success=False)
            self.assertEqual(json.loads((root / "failed/manifest.json").read_text())["status"], "failed")
            bars_fixture().assign(close=100.).to_parquet(bars, index=False)
            cli("generate", "--output", root / "flat-signals")
            cli("evaluate", "--bundle", root / "flat-signals", "--output", root / "flat-run")
            flat = json.loads((root / "flat-run/performance.json").read_text())
            self.assertEqual((flat["fills"], flat["net_pnl"], flat["final_equity"]), (0, 0., 100000.))
