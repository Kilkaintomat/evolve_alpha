"""Accounting invariants for the shared dashboard calculation contract."""

import copy
import json
import math
from pathlib import Path
import tempfile
import unittest

from alpha_view import metrics
from alpha_view.importers import load_financial_report


def sample_rows():
    return [
        {"time": "2025-01-01", "net_return": -0.1, "turnover": 1.0},
        {"time": "2025-01-02", "net_return": 0.2, "turnover": 0.5},
        {"time": "2025-01-03", "net_return": -0.25, "turnover": 2.0},
    ]


class MetricsTests(unittest.TestCase):
    def test_mean_daily_maximum_weight_includes_cash_and_allows_leverage(self):
        rows = sample_rows()
        for row, weight in zip(rows, [0.0, 0.25, 1.25]):
            row['max_abs_weight'] = weight
        self.assertEqual(metrics.summarize(rows)['max_abs_weight_mean'], 0.5)
        self.assertIsNone(metrics.summarize([])['max_abs_weight_mean'])
        del rows[1]['max_abs_weight']
        self.assertIsNone(metrics.summarize(rows)['max_abs_weight_mean'])
        for weight in [-0.1, True, float('nan'), float('inf')]:
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                metrics.summarize([dict(sample_rows()[0], max_abs_weight=weight)])

    def test_coverage_includes_cash_days_and_requires_complete_observations(self):
        rows = sample_rows()
        for row, names, universe in zip(rows, [0, 3, 6], [10, 12, 8]):
            row.update(names=names, universe_size=universe)
        result = metrics.summarize(rows)
        self.assertEqual(result["holdings_mean"], 3)
        self.assertEqual(result["universe_max"], 12)
        rows[1]["names"] = None
        self.assertIsNone(metrics.summarize(rows)["holdings_mean"])
        self.assertEqual(metrics.summarize(rows)["universe_max"], 12)
        del rows[0]["universe_size"]
        self.assertIsNone(metrics.summarize(rows)["universe_max"])
        self.assertIsNone(metrics.summarize([])["holdings_mean"])

    def test_coverage_rejects_invalid_counts(self):
        for key in ("names", "universe_size"):
            for value in (-1, 1.5, True):
                with self.subTest(key=key, value=value):
                    rows = sample_rows()
                    rows[0][key] = value
                    with self.assertRaises(ValueError):
                        metrics.summarize(rows)

    def test_cash_accounting_and_full_turnover_efficiency(self):
        rows = sample_rows()
        before = copy.deepcopy(rows)
        series = metrics.enrich_series(rows, initial_capital=100)
        card = metrics.summarize(rows, initial_capital=100, periods_per_year=3)
        self.assertEqual(rows, before)
        for row, equity, volume in zip(series, [90, 108, 81], [100, 45, 216]):
            self.assertAlmostEqual(row["equity"], equity)
            self.assertAlmostEqual(row["turnover_cash"], volume)
        self.assertAlmostEqual(card["pnl"], -19)
        self.assertAlmostEqual(card["turnover_total"], 361)
        self.assertAlmostEqual(card["pnl_per_turnover_bps"], -19 / 361 * 10000)
        self.assertAlmostEqual(card["total_return"], -0.19)
        self.assertAlmostEqual(card["cagr"], -0.19)
        self.assertAlmostEqual(card["max_drawdown"], -0.25)
        self.assertAlmostEqual(card["calmar"], -0.19 / 0.25)

    def test_calmar_uses_cagr_and_same_window_drawdown(self):
        rows = [{"time": "2025-01-01", "net_return": -.1, "turnover": 0},
                {"time": "2025-01-02", "net_return": .3, "turnover": 0}]
        result = metrics.summarize(rows, periods_per_year=2)
        self.assertAlmostEqual(result['calmar'], .17 / .1)
        self.assertIsNone(metrics.calmar_ratio(None, -.1))
        self.assertIsNone(metrics.calmar_ratio(1e308, -1e-308))

    def test_drawdown_includes_initial_capital(self):
        rows = [{"time": "2025-01-01", "net_return": -0.2, "turnover": 1}]
        self.assertAlmostEqual(metrics.enrich_series(rows)[0]["drawdown"], -0.2)

    def test_zero_turnover_and_constant_returns_are_undefined_ratios(self):
        rows = [{"time": "2025-01-0{}".format(i), "net_return": 0.01, "turnover": 0} for i in [1, 2]]
        result = metrics.summarize(rows)
        self.assertIsNone(result["pnl_per_turnover_bps"])
        self.assertIsNone(result["sharpe"])
        self.assertIsNone(result["calmar"])
        json.dumps(result, allow_nan=False)

    def test_empty_series_has_no_annualization(self):
        result = metrics.summarize([], initial_capital=200)
        self.assertEqual(result["n_bars"], 0)
        self.assertEqual(result["equity"], 200)
        self.assertEqual(result["max_drawdown"], 0)
        self.assertIsNone(result["cagr"])
        self.assertIsNone(result["calmar"])

    def test_bad_input_is_rejected(self):
        for key, value in [("net_return", math.nan), ("net_return", math.inf),
                           ("net_return", -1), ("net_return", "0.1"),
                           ("net_return", True), ("turnover", -1),
                           ("turnover", None), ("turnover", math.inf),
                           ("exposure", math.nan), ("time", "nonsense")]:
            with self.subTest(key=key, value=value):
                row = sample_rows()[0]
                row[key] = value
                with self.assertRaises(ValueError):
                    metrics.summarize([row])
        for initial in [0, -1, math.nan, True]:
            with self.assertRaises(ValueError):
                metrics.summarize([], initial_capital=initial)
        for required in ["time", "net_return", "turnover"]:
            row = sample_rows()[0]
            del row[required]
            with self.assertRaises(ValueError):
                metrics.summarize([row])

    def test_time_order_compares_instants_not_lexical_strings(self):
        rows = sample_rows()[:2]
        rows[0]["time"] = "2025-01-01T09:00:00+03:00"
        rows[1]["time"] = "2025-01-01T06:00:00Z"
        with self.assertRaises(ValueError):
            metrics.summarize(rows)
        with self.assertRaises(ValueError):
            metrics.summarize(list(reversed(sample_rows())))

    def test_sharpe_uses_sample_variance(self):
        rows = [{"time": "2025-01-01", "net_return": 0.1, "turnover": 1},
                {"time": "2025-01-02", "net_return": -0.05, "turnover": 1}]
        expected = 0.025 / math.sqrt(2 * 0.075 ** 2) * math.sqrt(252)
        self.assertAlmostEqual(metrics.summarize(rows)["sharpe"], expected)

    def test_custom_metric_is_discoverable_and_cannot_override_core(self):
        try:
            metrics.register_metric("test_average_turnover", "Average turnover", "number",
                                    lambda rows, ctx: sum(row["turnover"] for row in rows) / len(rows))
            card = metrics.summarize(sample_rows())
            self.assertAlmostEqual(card["test_average_turnover"], 3.5 / 3)
            self.assertIn("test_average_turnover", [item["key"] for item in metrics.metric_specs()])
            with self.assertRaises(ValueError):
                metrics.register_metric("pnl", "Wrong", "number", lambda rows, ctx: 0)
        finally:
            metrics._CUSTOM.pop("test_average_turnover", None)


class FinancialImportTests(unittest.TestCase):
    def setUp(self):
        try:
            import pandas as pd
            import pyarrow  # noqa: F401 - optional adapter dependency
        except ImportError:
            self.skipTest("optional pandas/pyarrow not installed")
        self.pd = pd
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "curves").mkdir()
        self.protocol = {
            "periods": {"test2025": ["2025-01-01", "2026-01-01"]},
            "timing": "next-session-open execution",
            "execution": "self-financing cash ledger",
            "formulas": {"cash_assets": "cash / assets"},
        }
        (self.root / "protocol.json").write_text(json.dumps(self.protocol))
        self.frame = pd.DataFrame({"net": [-0.001, 0.1], "equity": [0.999, 1.0989],
                                   "turnover": [1.0, 0.5], "gross_returns": [0.0, 0.101],
                                   "fees": [0.001, 0.001], "borrow": [0.0, 0.0]},
                                  index=pd.to_datetime(["2025-01-01", "2025-01-02"]))
        self.source = self.root / "curves" / "top20_cash_assets_test2025.parquet"
        self.frame.to_parquet(self.source)

    def test_import_preserves_full_turnover_scenario_and_provenance(self):
        config, entities = load_financial_report(self.root)
        self.assertEqual(config["source_protocol"], self.protocol)
        self.assertEqual(config["import"]["imported_count"], 1)
        entity = entities[0]
        self.assertEqual(entity["kind"], "alpha")
        self.assertEqual(entity["metadata"]["scenario"], "base")
        self.assertEqual(entity["metadata"]["signal"], "cash_assets")
        self.assertEqual(entity["metadata"]["period"], "test2025")
        self.assertEqual(len(entity["metadata"]["source_sha256"]), 64)
        self.assertEqual(entity["rows"][0]["turnover"], 1.0)
        self.assertAlmostEqual(metrics.summarize(entity["rows"])["turnover_total"], 1.4995)

    def test_malformed_ledger_does_not_silently_import(self):
        self.frame.loc[self.frame.index[-1], "equity"] = 5
        self.frame.to_parquet(self.source)
        with self.assertRaisesRegex(ValueError, "source equity"):
            load_financial_report(self.root)

    def test_pattern_is_bounded_and_empty_matches_fail(self):
        with self.assertRaises(ValueError):
            load_financial_report(self.root, "../*.parquet")
        with self.assertRaises(ValueError):
            load_financial_report(self.root, "absent*")
        with self.assertRaises(ValueError):
            load_financial_report(self.root, limit=0)


if __name__ == "__main__":
    unittest.main()
