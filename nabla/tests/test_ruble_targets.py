import json
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from alpha_factory import ruble_targets, target_shares

DEMO = ROOT / "experiments/demo/sber-allocation-rub.json"
STRATEGY = ROOT / "strategies/target-shares/sber_allocation_rub.py"


class RubleTargetTests(unittest.TestCase):
    def setUp(self):
        self.times = pd.date_range("2025-01-15 10:01", periods=6, freq="min", tz="Europe/Moscow")
        self.bars = pd.DataFrame({"symbol": "SBER", "bar_start": self.times - pd.Timedelta(minutes=1),
                                  "bar_end": self.times, "board": "TQBR", "volume": 10000, "close": 320.})
        self.lots = {"SBER": 10}

    def target(self, i, rub, symbol="SBER"):
        return (f"id-{i}", self.times[i], self.times[-1], symbol, rub)

    def frame(self, *rows):
        return pd.DataFrame(rows, columns=ruble_targets.COLUMNS)

    def test_existing_holding_repeat_short_and_exit(self):
        targets = self.frame(self.target(0, 12800), self.target(1, 200000), self.target(2, 200000),
                             self.target(3, -200000), self.target(4, 0))
        signals, audit = ruble_targets.size_targets(targets, self.bars, self.lots)
        self.assertEqual(signals.target_shares.tolist(), [40, 620, 620, -620, 0])
        self.assertEqual(audit.price_rub.tolist(), [320.] * 5)
        result = target_shares.simulate(self.bars, signals, json.loads(DEMO.read_text()))
        # First buy 40; the next allocation buys only 580. The repeated allocation has no fill.
        self.assertEqual(result["fills"].shares.tolist()[:2], [40, 580])
        self.assertNotIn("id-2", result["fills"].decision_id.tolist())

    def test_portfolio_prices_asof_and_no_lookahead(self):
        other = self.bars.assign(symbol="NLMK", close=20.01)
        other = other[other.bar_end != self.times[1]]
        bars = pd.concat([self.bars, other], ignore_index=True)
        lots = {"SBER": 10, "NLMK": 5}
        targets = self.frame(self.target(1, Decimal("-100.05"), "NLMK"), self.target(1, Decimal("200000")))
        with self.assertRaisesRegex(ValueError, "No eligible close"):
            ruble_targets.size_targets(targets, bars, lots)
        signals, audit = ruble_targets.size_targets(targets, bars, lots, 1)
        self.assertEqual(signals.target_shares.tolist(), [-5, 620])
        self.assertEqual(audit.price_at.tolist(), [self.times[0], self.times[1]])
        changed = bars.copy()
        changed.loc[changed.bar_end > self.times[1], "close"] = 1.
        pd.testing.assert_frame_equal(audit, ruble_targets.size_targets(targets, changed, lots, 1)[1])
        with self.assertRaisesRegex(ValueError, "No eligible close"):
            ruble_targets.size_targets(targets, bars[bars.bar_end > self.times[1]], lots, 60)

    def test_mixed_symbol_dtypes_and_integer_price_with_missing_other_leg(self):
        other = self.bars.iloc[1:].assign(symbol="NLMK")
        bars = pd.concat([self.bars, other], ignore_index=True).assign(close=2**53 + 1)
        targets = self.frame(self.target(0, 2**53), self.target(0, 0, "NLMK")).astype({"symbol": "string"})
        signals, audit = ruble_targets.size_targets(targets, bars, {"NLMK": 1, "SBER": 1})
        self.assertEqual(signals.target_shares.tolist(), [0, 0])
        self.assertEqual(audit.price_rub.iloc[0], 2**53 + 1)
        self.assertTrue(pd.isna(audit.price_rub.iloc[1]))

    def test_validation_and_zero_without_a_price(self):
        row = self.target(0, 200000)
        repeated = self.frame(row, row)
        signals, _ = ruble_targets.size_targets(repeated, self.bars, self.lots)
        self.assertEqual(len(target_shares.schedule(signals, self.lots)), 1)
        for raw in (self.frame(row, self.target(0, 200001)), self.frame(self.target(0, float("inf"))),
                    self.frame(self.target(0, 10**25)), self.frame(self.target(0, True))):
            with self.assertRaises(ValueError):
                ruble_targets.size_targets(raw, self.bars, self.lots)
        with self.assertRaises(ValueError):
            ruble_targets.size_targets(self.frame(row), self.bars, {"SBER": 10, "NLMK": 1})
        zero, audit = ruble_targets.size_targets(self.frame(self.target(0, 0)), self.bars.iloc[1:], self.lots)
        self.assertEqual(zero.target_shares.tolist(), [0])
        self.assertTrue(pd.isna(audit.price_at.iloc[0]))
        empty, _ = ruble_targets.size_targets(self.frame(row).iloc[:0], self.bars, self.lots)
        self.assertTrue(empty.empty)

    def test_cli_bundle_strategy_file_and_replay(self):
        def cli(*args, ok=True):
            r = subprocess.run([sys.executable, str(ROOT / "scripts/af.py"), "target-shares", *map(str, args)],
                               cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode == 0, ok, r.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bars = root / "bars.parquet"
            self.bars.to_parquet(bars)
            bundle, second = root / "bundle", root / "from-file"
            cli("generate-rub", "--bars", bars, "--strategy", STRATEGY, "--config", DEMO, "--output", bundle)
            cli("generate-rub", "--bars", bars, "--targets", bundle/"ruble-targets.parquet",
                "--config", DEMO, "--output", second)
            self.assertEqual((bundle/"signals.parquet").read_bytes(), (second/"signals.parquet").read_bytes())
            meta = json.loads((bundle/"manifest.json").read_text())
            self.assertEqual((meta["input_schema"], meta["schema"]), ("target-rub-v1", "target-shares-v1"))
            for dirname in ("run", "replay"):
                cli("evaluate", "--bars", bars, "--bundle", bundle, "--output", root/dirname)
            for path in (root/"run").iterdir():
                self.assertEqual(path.read_bytes(), (root/"replay"/path.name).read_bytes())
            fills = pd.read_parquet(root/"run/fills.parquet")
            self.assertEqual(fills.shares.tolist(), [620])
            self.assertEqual(fills.price.iloc[0] * fills.shares.iloc[0], 198400)
            bad = root / "invalid.parquet"
            self.frame(self.target(0, float("inf"))).to_parquet(bad)
            cli("generate-rub", "--bars", bars, "--targets", bad, "--config", DEMO, "--output", root/"failed", ok=False)
            self.assertEqual(json.loads((root/"failed/manifest.json").read_text())["status"], "failed")
