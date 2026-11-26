import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from alpha_factory.target_weights import SIGNAL_COLUMNS, decisions, market, simulate


def config(symbols):
    cfg = json.loads((ROOT / "experiments/demo/target-weights.json").read_text())
    return dict(cfg, lot_sizes=dict.fromkeys(symbols, 1), initial_cash=1000., fee_bps=10., participation=1.)


def bars(prices, volumes, times):
    return pd.DataFrame([(t, s, price, volume) for t, pp, vv in zip(times, prices, volumes, strict=True)
                         for s, price, volume in zip("ABC", pp, vv)],
                        columns=["bar_end", "symbol", "close", "volume"])


def snapshots(times, targets):
    return pd.DataFrame([(t, s, weight) for t, target in zip(times, targets, strict=True)
                         for s, weight in zip("ABC", target)], columns=SIGNAL_COLUMNS)


class TargetWeightsTests(unittest.TestCase):
    def setUp(self):
        self.times = pd.date_range("2015-03-19 18:38", periods=4, freq="min", tz="Europe/Moscow")

    def test_lag_repeat_target_and_exit(self):
        b = bars([[10], [11], [12], [13]], [[100]] * 4, self.times)
        s = snapshots(self.times[:3], [[.5], [.5], [0.]])
        trades, account, positions = simulate(b, s, config("A"))
        self.assertEqual(trades.shares.tolist(), [50, -50])
        self.assertEqual(trades.bar_end.tolist(), [self.times[1], self.times[3]])
        self.assertEqual(positions.shares.tolist(), [0, 50, 50, 0])
        self.assertAlmostEqual(account.equity.iloc[-1], 1000 + 50 * (13 - 11) - 1.2)

    def test_partial_pair_carries_open_leg_across_sessions(self):
        clock = [self.times[0], self.times[1], self.times[2] + pd.Timedelta(days=1)]
        b = bars([[10, 20], [11, 19], [12, 17]], [[100, 100], [100, 0], [100, 100]], clock)
        trades, acct, pos = simulate(b, snapshots(clock[:1], [[.2, -.2]]), config("AB"))
        self.assertEqual(trades.shares.tolist(), [20, -10])
        self.assertEqual(pos.shares.tolist(), [0, 0, 20, 0, 20, -10])
        self.assertAlmostEqual(acct.equity.iloc[-1], 1000 + 20 * (12 - 11) - .22 - .17)

    def test_three_asset_snapshot_and_lot_rounding(self):
        cfg = dict(config("ABC"), lot_sizes={"A": 1, "B": 10, "C": 2})
        b = bars([[11, 7, 30]] * 2, [[100, 100, 100]] * 2, self.times[:2])
        s = snapshots(self.times[:1], [[.25, -.25, .25]])
        trades, _, _ = simulate(b, s, cfg)
        self.assertEqual(trades.shares.tolist(), [22, -30, 8])
        for invalid in (s.iloc[:2], pd.concat([s, s]), s.assign(weight=.5),
                        s.assign(decision_at=self.times[3]), s.assign(weight=float("nan"))):
            with self.assertRaises(ValueError):
                decisions(invalid, b, cfg["lot_sizes"])

    def test_prefix_invariance(self):
        prepare = runpy.run_path(str(ROOT / "experiments/demo/prepare_target_bars.py"))["prepare"]
        candidate = runpy.run_path(str(ROOT / "strategies/target-weights/pair_reversion.py"))["generate"]
        cfg = config(["CHMF", "NLMK"])
        full = prepare(None)
        symbols = list(cfg["lot_sizes"])
        def signals(frame):
            return candidate(frame, symbols, cfg["parameters"]).reset_index(drop=True)
        reference = signals(full)
        cutoff = full.bar_end.sort_values().unique()[35]
        prefix = full[full.bar_end <= cutoff]
        self.assertGreater(len(reference[reference.decision_at <= cutoff]), 0)
        pd.testing.assert_frame_equal(reference[reference.decision_at <= cutoff], signals(prefix))

    def test_rejects_invalid_bars_and_minutes(self):
        prepare = runpy.run_path(str(ROOT / "experiments/demo/prepare_target_bars.py"))["prepare"]
        b = prepare(None)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bars.parquet"
            for invalid in (b.assign(bar_end=b.bar_start), b.assign(volume=-10),
                            b.assign(board="OTHER"), b.assign(close=float("inf"))):
                invalid.to_parquet(path)
                with self.assertRaises(ValueError):
                    market(path, config(["CHMF", "NLMK"]))

    def test_replay_is_independent_and_rejects_modified_signals(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            prepare = runpy.run_path(str(ROOT / "experiments/demo/prepare_target_bars.py"))["prepare"]
            path = base / "bars.parquet"
            prepare(None).to_parquet(path)
            command = [sys.executable, str(ROOT / "scripts/af.py"), "target-weights"]
            bundle = base / "signals"
            subprocess.run(command + ["generate", "--bars", str(path), "--output", str(bundle)],
                           check=True, capture_output=True)
            (bundle / "candidate.py").unlink()
            def evaluate(dest):
                return subprocess.run(command + ["evaluate", "--bars", str(path), "--bundle", str(bundle),
                                                 "--output", str(dest)], capture_output=True)
            self.assertEqual(evaluate(base / "ok").returncode, 0)
            (bundle / "signals.parquet").write_bytes(b"modified")
            self.assertNotEqual(evaluate(base / "failed").returncode, 0)
            manifest = json.loads((base / "failed/manifest.json").read_text())
            self.assertEqual(manifest["status"], "failed")
            self.assertIn("Signal artifact modified", manifest["error"])
