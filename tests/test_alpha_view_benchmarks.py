"""Benchmark alignment, immutable alpha accounting and offline snapshot handling."""
import copy
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from alpha_view import benchmarks as b
from alpha_view.metrics import enrich_series, summarize
from alpha_view.sdk import RunWriter
from alpha_view.server import API


def snapshot(start="2024-02-28", values=(2., 2.01, 2.02, 2.03)):
    day = dt.date.fromisoformat(start)
    return {"schema_version": 1, "source_url": b.SOURCE_URL, "observations": [
        {"date": (day + dt.timedelta(days=i)).isoformat(), "index": value}
        for i, value in enumerate(values)]}


class RuoniaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "benchmarks" / "ruonia_index.json"
        b.save_index(self.path, snapshot())

    def curve(self, dates):
        return enrich_series([{"time": day, "net_return": .01, "turnover": .5} for day in dates], initial_capital=100)

    def test_official_index_ratio_uses_calendar_dates_and_leap_day(self):
        rows = self.curve(["2024-02-28", "2024-03-02"])
        original = copy.deepcopy(rows)
        result, info = b.with_ruonia(rows, {"initial_capital": 100}, self.root)
        self.assertEqual(result[0]["ruonia_equity"], 100)
        self.assertAlmostEqual(result[-1]["ruonia_equity"], 101.5)
        self.assertAlmostEqual(result[-1]["ruonia_pnl"], 1.5)
        self.assertAlmostEqual(info["total_return"], .015)
        self.assertAlmostEqual(result[-1]["total_return"], .0201)
        self.assertEqual(rows, original)
        self.assertEqual(info["base_date"], "2024-02-28")
        self.assertTrue(info["available"])

    def test_intraday_does_not_invent_hourly_interest(self):
        rows = self.curve(["2024-02-28T10:00:00Z", "2024-02-28T18:00:00Z", "2024-02-29T10:00:00Z"])
        result, _ = b.with_ruonia(rows, {"initial_capital": 100}, self.root)
        self.assertEqual([r["ruonia_equity"] for r in result[:2]], [100, 100])
        self.assertAlmostEqual(result[2]["ruonia_equity"], 100.5)

    def test_no_extrapolation_or_partial_benchmark(self):
        for dates in [["2024-02-27", "2024-02-29"], ["2024-03-01", "2024-03-03"]]:
            result, info = b.with_ruonia(self.curve(dates), {"initial_capital": 100}, self.root)
            self.assertFalse(info["available"])
            self.assertTrue(all("ruonia_equity" not in row for row in result))

    def test_ruble_benchmark_is_disabled_for_other_currencies(self):
        _, info = b.with_ruonia(self.curve(["2024-02-28"]), {"initial_capital": 100, "currency": "USD"}, self.root)
        self.assertFalse(info["available"])

    def test_corrupt_snapshot_keeps_alpha_visible(self):
        self.path.write_text("corrupt")
        rows = self.curve(["2024-02-28"])
        result, info = b.with_ruonia(rows, {"initial_capital": 100}, self.root)
        self.assertFalse(info["available"])
        self.assertEqual(result[0]["equity"], rows[0]["equity"])

    def test_calendar_peak_and_snapshot_replacement_are_used(self):
        rows = self.curve(["2024-02-28", "2024-03-02"])
        _, before = b.with_ruonia(rows, {"initial_capital": 100}, self.root)
        b.save_index(self.path, snapshot(values=(2., 2.2, 2.1, 2.05)))
        result, after = b.with_ruonia(rows, {"initial_capital": 100}, self.root)
        self.assertAlmostEqual(result[-1]["ruonia_drawdown"], 2.05 / 2.2 - 1)
        self.assertNotEqual(before["snapshot_sha256"], after["snapshot_sha256"])

    def test_api_sampling_keeps_benchmark_aligned_and_alpha_metrics_unchanged(self):
        b.save_index(self.path, snapshot(start="2025-01-01", values=[2 + i / 1000 for i in range(80)]))
        rows = [{"time": row["date"], "net_return": (-1)**i * .01, "turnover": .3}
                for i, row in enumerate(json.loads(self.path.read_text())["observations"])]
        with RunWriter.create(self.root, "Benchmark test", {"initial_capital": 100}, run_id="run") as writer:
            writer.entity("alpha")
            writer.append("alpha", rows)
        api = API(self.root)
        result = api.route("/api/runs/run/entities/alpha", {"max_points": ["20"]})
        self.assertEqual(result["entity"]["metrics"], summarize(rows, initial_capital=100))
        self.assertLessEqual(len(result["series"]), 20)
        self.assertEqual(result["total_points"], 80)
        for row in result["series"]:
            day = dt.date.fromisoformat(row["time"][:10])
            i = (day - dt.date(2025, 1, 1)).days
            self.assertAlmostEqual(row["ruonia_equity"], 100 * (2 + i / 1000) / 2)
        stored = api.store.snapshot("run", "alpha")[1]
        self.assertTrue(all("ruonia_equity" not in row for row in stored))

    def test_cbr_parser_reads_index_not_annual_rate_and_rejects_bad_calendar(self):
        html = '<table><tr><th>Дата</th><th>Индекс</th><th>1 месяц</th></tr><tr><td>29.02.2024</td><td>2,01</td><td>16,5</td></tr><tr><td>28.02.2024</td><td>2,00</td><td>16,4</td></tr></table>'
        self.assertEqual(b.parse_cbr_index(html), snapshot(values=(2., 2.01))["observations"])
        for broken in [html.replace('Индекс', 'Ставка'), html.replace('29.02.2024', '02.03.2024'),
                       html.replace('29.02.2024', '28.02.2024'), html.replace('2,01', 'NaN')]:
            with self.assertRaises(ValueError):
                b.parse_cbr_index(broken)

    def test_invalid_update_does_not_replace_existing_snapshot(self):
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            b.save_index(self.path, snapshot(values=(2., 0)))
        self.assertEqual(self.path.read_bytes(), before)

    @mock.patch("alpha_view.benchmarks.urlopen")
    def test_downloader_rejects_default_week_instead_of_requested_history(self, fetch):
        fetch.return_value.__enter__.return_value.read.return_value = b'<table><tr><th>\xd0\x94\xd0\xb0\xd1\x82\xd0\xb0</th><th>\xd0\x98\xd0\xbd\xd0\xb4\xd0\xb5\xd0\xba\xd1\x81</th></tr><tr><td>01.03.2024</td><td>2,0</td></tr></table>'
        with self.assertRaisesRegex(ValueError, "requested date range"):
            b.download_index("2024-02-28", "2024-03-01")


if __name__ == "__main__":
    unittest.main()
