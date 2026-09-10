"""Unit tests for scripts/plot_tk_backtest.py (Plan 05-07, backtest figures tool).

Synthetic panels only (no data/panel access): the top-k book is driven by
simulate_topk_dropout on tiny frames, the RUONIA benchmark row is checked
against the calendar-day accrual convention, tables and figures are written to
tmp dirs, and the markdown obeys the report language rules.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import plot_tk_backtest as ptb  # noqa: E402

FACTOR_CODE = """
def entrypoint(panel):
    px = panel["close"].unstack("secid")
    return (px / px.shift(5) - 1.0).rank(axis=1, pct=True)
"""


def _panel(n_days=140, n_names=12, start="2018-01-02", ruonia=7.5, seed=21):
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, periods=n_days, freq="B")
    secids = [f"S{i}" for i in range(n_names)]
    idx = pd.MultiIndex.from_product([dates, secids], names=["begin", "secid"])
    ret = rng.normal(0.0003, 0.02, size=(n_days, n_names))
    close = 100.0 * np.cumprod(1.0 + ret, axis=0)
    df = pd.DataFrame(index=idx)
    df["ret"] = ret.reshape(-1)
    df["close"] = close.reshape(-1)
    df["dividend"] = 0.0
    df["ruonia"] = ruonia
    return df


SPAN = (pd.Timestamp("2018-03-01"), pd.Timestamp("2018-12-31"))


class TestRunSpan:
    def test_metrics_present_and_finite(self):
        sim = ptb.run_span(FACTOR_CODE, _panel(), SPAN, k=5, n_drop=1, fee=3e-4)
        row = ptb.metrics_row(sim)
        for key in ("net_pnl", "cagr", "ruonia_cagr", "sharpe_ruonia_excess",
                    "calmar", "mdd", "ulcer", "martin", "turnover_ann",
                    "mean_n_held", "fees_total"):
            assert np.isfinite(row[key]), key
        assert row["days"] > 0 and row["swaps"] >= 0

    def test_sim_start_respected(self):
        sim = ptb.run_span(FACTOR_CODE, _panel(), SPAN, k=5, n_drop=1, fee=3e-4)
        assert sim["equity"].index.min() >= SPAN[0]

    def test_net_pnl_matches_equity(self):
        sim = ptb.run_span(FACTOR_CODE, _panel(), SPAN, k=5, n_drop=1, fee=3e-4)
        eq = sim["equity"]
        assert eq.iloc[0] < 1.0  # Entry commission must remain in the plotted return.
        assert sim["net_pnl"] == pytest.approx(eq.iloc[-1] - 1.0, rel=1e-9)


class TestRuoniaStats:
    def test_accrual_rate(self):
        # 7.5% годовых по календарным дням: CAGR на 252 торговых днях ~7.5%
        panel = _panel(n_days=260, ruonia=7.5)
        span = (pd.Timestamp("2018-01-02"), pd.Timestamp("2019-06-30"))
        r = ptb.ruonia_stats(panel, span)
        assert r["cagr"] == pytest.approx(0.075, rel=0.06)
        assert r["net_pnl"] > 0
        assert len(r["equity"]) == r["days"]

    def test_span_slicing(self):
        panel = _panel(n_days=260)
        narrow = (pd.Timestamp("2018-06-01"), pd.Timestamp("2018-08-31"))
        r = ptb.ruonia_stats(panel, narrow)
        assert r["equity"].index.min() >= narrow[0]
        assert r["equity"].index.max() <= narrow[1]


class TestTables:
    def _rows(self):
        sim = ptb.run_span(FACTOR_CODE, _panel(), SPAN, k=5, n_drop=1, fee=3e-4)
        row = ptb.metrics_row(sim)
        factor_rows = {"abcd1234": {"fit": row, "select": row}}
        rb = ptb.ruonia_stats(_panel(), SPAN)
        ruonia_rows = {"fit": rb, "select": rb}
        return factor_rows, ruonia_rows

    def test_json_and_md_written(self, tmp_path):
        factor_rows, ruonia_rows = self._rows()
        oj, om = tmp_path / "m.json", tmp_path / "m.md"
        ptb.write_tables("exp_test", factor_rows, ruonia_rows, oj, om,
                         k=10, n_drop=1, fee_bps=3.0)
        payload = json.loads(oj.read_text())
        assert payload["factors"]["abcd1234"]["fit"]["net_pnl"] is not None
        assert "equity" not in payload["ruonia"]["fit"]
        md = om.read_text()
        assert "abcd1234" in md and "RUONIA (бенчмарк)" in md
        assert "fit" in md and "select" in md

    def test_research_only_flag_in_outputs(self, tmp_path):
        factor_rows, ruonia_rows = self._rows()
        oj, om = tmp_path / "m.json", tmp_path / "m.md"
        ptb.write_tables("exp_test", factor_rows, ruonia_rows, oj, om,
                         k=10, n_drop=1, fee_bps=3.0, research_only=True)
        assert json.loads(oj.read_text())["research_only"] is True
        assert "research-only" in om.read_text()

    def test_md_language_rules(self, tmp_path):
        factor_rows, ruonia_rows = self._rows()
        oj, om = tmp_path / "m.json", tmp_path / "m.md"
        ptb.write_tables("exp_test", factor_rows, ruonia_rows, oj, om,
                         k=10, n_drop=1, fee_bps=3.0)
        md = om.read_text().lower()
        for word in ("дышат", "пост-мортем", "яма", "боевой", "постмортем"):
            assert word not in md, word


class TestFigures:
    def test_fig_growth_written(self, tmp_path):
        sim = ptb.run_span(FACTOR_CODE, _panel(), SPAN, k=5, n_drop=1, fee=3e-4)
        eq = sim["equity"] / sim["equity"].iloc[0]
        rb = ptb.ruonia_stats(_panel(), SPAN)
        out = tmp_path / "backtest_fit.pdf"
        ptb.fig_growth("exp_test", "fit", {"abcd1234": eq}, rb["equity"], out)
        assert out.stat().st_size > 0

    def test_fig_factor_written(self, tmp_path):
        sim = ptb.run_span(FACTOR_CODE, _panel(), SPAN, k=5, n_drop=1, fee=3e-4)
        out = tmp_path / "backtest_abcd1234.png"
        ptb.fig_factor("abcd1234", {"fit": sim, "select": sim}, out,
                       research_only=True)
        assert out.stat().st_size > 0

    def test_fig_factor_missing_span_ok(self, tmp_path):
        sim = ptb.run_span(FACTOR_CODE, _panel(), SPAN, k=5, n_drop=1, fee=3e-4)
        out = tmp_path / "backtest_partial.png"
        ptb.fig_factor("abcd1234", {"fit": sim}, out)
        assert out.stat().st_size > 0
