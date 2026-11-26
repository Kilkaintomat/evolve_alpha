from copy import deepcopy
from hashlib import sha256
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
from alpha_factory import corporate_actions as ca, minute_event_replay as replay

prepare = runpy.run_path(str(ROOT / "experiments/demo/prepare_corporate_actions.py"))["prepare"]


def at(day, time):
    return pd.Timestamp(f"2025-01-{day} {time}", tz=ca.MOSCOW)


class EventReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        prepare(cls.root / "inputs")
        cls.addClassCleanup(cls.temp.cleanup)

    def load(self, name):
        path = self.root / "inputs" / name
        return (pd.read_parquet(path / "bars.parquet"), pd.read_parquet(path / "targets.parquet"),
                json.loads((path / "config.json").read_text()), json.loads((path / "events.json").read_text()))

    def cli(self, name, out, override=()):
        source = self.root / "inputs" / name
        return subprocess.run([sys.executable, ROOT / "scripts/af.py", "target-shares", "evaluate-events",
                               "--bars", source / "bars.parquet", "--targets", source / "targets.parquet",
                               "--config", source / "config.json", "--events", source / "events.json",
                               "--output", out, *override], cwd=self.root, text=True, capture_output=True)

    def test_six_contract_examples_through_cli(self):
        # ex-date cash after first bar, entitlement, closing shares, final cash, equity and PnL
        cases = {"long": (10000, 870, 0, 10870, 10870, -130),
                 "first-buy": (2000, 0, 100, 2000, 11000, 0),
                 "short": (12000, -870, 0, 11130, 11130, 130),
                 "partial": (7000, 348, 40, 7348, 10948, -52),
                 "split": (500, 0, 20, 500, 1500, 0),
                 "combined": (500, 17.4, 20, 517.4, 1497.4, -2.6)}
        for name, (cash, pending, shares, final_cash, equity, pnl) in cases.items():
            with self.subTest(name=name):
                out = self.root / name
                result = self.cli(name, out)
                self.assertEqual(result.returncode, 0, result.stderr)
                account = pd.read_parquet(out / "account.parquet").set_index("as_of")
                inventory = pd.read_parquet(out / "positions.parquet").set_index("as_of")
                fills = pd.read_parquet(out / "fills.parquet")
                perf = json.loads((out / "performance.json").read_text())
                self.assertEqual(account.loc[at(15, "10:01"), ["cash", "pending"]].tolist(), [cash, pending])
                self.assertEqual(inventory.iloc[-1].shares, shares)
                self.assertEqual((perf["final_cash"], perf["final_pending"], perf["final_equity"]),
                                 (final_cash, 0, equity))
                self.assertAlmostEqual(perf["net_pnl"], pnl, places=8)
                self.assertTrue(set(fills.decision_id) <= {"previous", "ex-date"})
                if name in ("combined", "split"):
                    self.assertEqual(inventory.loc[at(14, "18:30")].tolist()[1:], [10, 15, 5])
                    self.assertEqual(inventory.loc[at(15, "00:00")].tolist()[1:], [20, 30, 10])
                    self.assertEqual(inventory.loc[at(15, "18:30")].remaining_shares, 0)
                    self.assertEqual((perf["fills"], perf["turnover_rub"], perf["fees"]), (1, 1000, 0))
                if name == "long":
                    self.assertEqual(account.loc[at(14, "18:30"), ["cash", "equity"]].tolist(), [1000, 11000])
                    self.assertEqual(account.loc[at(20, "10:00"), ["cash", "pending"]].tolist(), [10870, 0])

    def test_cli_report_and_manifest_reproduce_all_artifacts(self):
        outputs = [self.root / name for name in ("repeat-a", "repeat-b")]
        for out in outputs:
            result = self.cli("long", out)
            self.assertEqual(result.returncode, 0, result.stderr)
        a, b = outputs
        self.assertEqual((a / "manifest.json").read_bytes(), (b / "manifest.json").read_bytes())
        hashes = json.loads((a / "manifest.json").read_text())["artifacts"]
        self.assertEqual(set(hashes), {p.name for p in a.iterdir()} - {"manifest.json"})
        for filename, digest in hashes.items():
            self.assertEqual(sha256((a / filename).read_bytes()).hexdigest(), digest)
            self.assertEqual((a / filename).read_bytes(), (b / filename).read_bytes())
        report = (a / "report.md").read_text()
        self.assertIn("| Начисление | 100 |", report)
        self.assertIn("| Выплата | — |", report)
        self.assertIn("| Чистый PnL, ₽ | -130,00 |", report)

    def test_report_retains_unsettled_payment_and_missing_mark(self):
        bars, _, _, snap = self.load("combined")
        bars_path = self.root / "truncated.parquet"
        bars.iloc[:2].to_parquet(bars_path, index=False)
        snap["events"][1]["pay_date"] = "2025-01-21"
        event_path = self.root / "future-payment.json"
        event_path.write_text(json.dumps(snap))
        out = self.root / "unsettled"
        result = self.cli("combined", out, ["--bars", bars_path, "--events", event_path])
        self.assertEqual(result.returncode, 0, result.stderr)
        report = (out / "report.md").read_text()
        self.assertIn("дата выплаты 2025-01-21", report)
        self.assertNotIn("| Выплата |", report)
        self.assertIn("| Чистый PnL, ₽ | нет оценки |", report)
        self.assertIn("| Ожидающие выплаты за вычетом обязательств, ₽ | 17,40 |", report)

    def test_payment_calendar_order_basis_and_duplicates(self):
        bars, targets, config, snap = self.load("combined")
        split, div = snap["events"]
        for date, expected in (("2025-01-15", at(15, "10:00")), ("2025-01-18", at(20, "10:00")),
                               ("2025-01-21", None)):
            event = dict(div, share_basis="pre_split", pay_date=date)
            snapshot = dict(snap, events=[event, split, deepcopy(event)])
            result = replay.simulate(bars, targets, config, snapshot)
            journal = result["events"].set_index("posting")
            self.assertEqual(journal.loc["entitlement", "basis_shares"], 10)
            self.assertEqual(journal.loc["entitlement", "pending_delta"], 8.7)
            if expected is None:
                self.assertNotIn("payment", journal.index)
                self.assertEqual(result["account"].iloc[-1].pending, 8.7)
            else:
                self.assertEqual(journal.loc["payment", "as_of"], expected)
                self.assertEqual(journal.loc["payment", "cash_delta"], 8.7)

    def test_midnight_and_missing_post_ex_quote(self):
        bars, targets, config, snap = self.load("combined")
        old = bars.iloc[[0]].assign(bar_end=at(15, "00:00"), bar_start=at(14, "23:59"), close=100., volume=0)
        bars = pd.concat([bars.iloc[:2], old, bars.iloc[3:]], ignore_index=True)
        result = replay.simulate(bars, targets, config, snap)
        account = result["account"].set_index("as_of")
        for time in (at(15, "00:00"), at(20, "10:00")):
            self.assertTrue(account.loc[time, "stale"])
            self.assertTrue(pd.isna(account.loc[time, "equity"]))
        self.assertEqual(account.loc[at(20, "10:01"), "equity"], 1497.4)
        no_quote = replay.simulate(bars.iloc[:-1], targets, config, snap)["account"].iloc[-1]
        self.assertTrue(no_quote.stale)
        self.assertTrue(pd.isna(no_quote.net_pnl))

    def test_split_only_adjusts_inherited_leg_and_preserves_order_id(self):
        bars, targets, config, snap = self.load("split")
        config["lot_sizes"]["B"] = 1
        bars = pd.concat([bars, bars.assign(symbol="B", close=20.)])
        targets = pd.concat([targets, targets.assign(symbol="B", target_shares=-15)], ignore_index=True)
        additional = targets.assign(decision_id="premarket", decision_at=at(15, "09:30"), target_shares=[24, -12])
        targets = pd.concat([targets, additional], ignore_index=True)
        result = replay.simulate(bars, targets, config, snap)
        pos = result["positions"].pivot(index="as_of", columns="symbol", values="target_shares")
        self.assertEqual(pos.loc[at(15, "00:00")].to_dict(), {"DEMO": 30, "B": -15})
        self.assertEqual(pos.loc[at(15, "09:30")].to_dict(), {"DEMO": 24, "B": -12})
        self.assertEqual(result["decisions"].decision_id.tolist(), ["previous", "premarket"])

    def test_bad_snapshots_fail_and_invalid_split_leaves_no_published_run(self):
        bars, targets, config, snap = self.load("combined")
        split, div = snap["events"]
        for bad in ([div, dict(div, revision=2)], [split, dict(split, event_id="second")],
                    [dict(div, available_at="2025-01-14")], [dict(div, pay_date="2025-01-10")],
                    [dict(div, currency="USD")], [dict(div, amount_per_share="1e1")],
                    [dict(div, ex_date="2025-01-18")]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                replay.simulate(bars, targets, config, dict(snap, events=bad))
        # In a 1:2 reverse split the 10 held shares convert but the active target of 15 does not.
        path = self.root / "bad-split.json"
        path.write_text(json.dumps(dict(snap, events=[dict(split, new_shares=1, old_shares=2)])))
        out = self.root / "invalid"
        result = self.cli("combined", out, ["--events", path])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("demo-split-1 DEMO", result.stderr)
        self.assertEqual(json.loads((out / "manifest.json").read_text())["status"], "failed")
        self.assertFalse((out / "fills.parquet").exists())

    def test_reverse_split_missing_snapshot_and_rounding(self):
        bars, targets, config, snap = self.load("split")
        split = dict(snap["events"][0], new_shares=1, old_shares=5)
        result = replay.simulate(bars, targets, config, dict(snap, events=[split]))
        pos = result["positions"].set_index("as_of")
        self.assertEqual(pos.loc[at(15, "00:00"), ["shares", "target_shares"]].tolist(), [2, 3])
        with self.assertRaisesRegex(ValueError, "fractional"):
            replay.simulate(bars, targets.assign(target_shares=11), config, dict(snap, events=[split]))
        self.assertEqual(str(ca.entitlement(-10, {"amount_per_share": "0.05"})), "-0.44")
        result = self.cli("split", self.root / "missing", ["--events", self.root / "missing-input.json"])
        self.assertNotEqual(result.returncode, 0)

    def test_no_actions_matches_independent_pov_with_costs(self):
        from alpha_factory import target_shares
        bars, targets, config, snap = self.load("long")
        config.update(participation=.5, fee_bps=10.)
        base = target_shares.simulate(bars, targets, dict(config, evaluator=target_shares.EVALUATOR))
        actual = replay.simulate(bars, targets, config, dict(snap, events=[]))
        for col in ("decision_id", "shares", "price", "fee"):
            self.assertEqual(base["fills"][col].tolist(), actual["fills"][col].tolist())
        for col in ("cash", "equity"):
            times = base["account"].set_index("as_of")
            self.assertEqual(times[col].tolist(), actual["account"].set_index("as_of").loc[times.index, col].tolist())
