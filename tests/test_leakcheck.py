"""Leak detection and 2026-07-01 statistical-gate fixes.

The prefix-replay check must catch full-history normalization (a leak no negative-shift regex
can see) and pass honest trailing-window factors; the helper SHIFT/DELTA guard must reject
negative periods; the Newey-West t-stat must not exceed the iid t-stat on autocorrelated
series; per-stock ADF must separate stationary panels from random walks.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_research.leakcheck import prefix_consistency, scan_source, check_factor_code
from factor_research.pool import adf_by_name, ic_tstat_nw, ic_tstat_of
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "alpha_factors"))
import helper  # noqa: E402


def _panel(n_bars: int = 300, n_names: int = 8, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2021-01-04", periods=n_bars, freq="B")
    cols = [f"S{i}" for i in range(n_names)]
    px = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.02, (n_bars, n_names)), axis=0)),
                      index=dates, columns=cols)
    long = px.stack()
    long.index.names = ["begin", "secid"]
    return pd.DataFrame({"adj_close": long, "ret": long.groupby(level="secid").pct_change()})


class TestPrefixReplay:
    def test_causal_factor_passes(self):
        def entry(panel):
            px = panel["adj_close"].unstack("secid")
            return (px / px.rolling(20, min_periods=10).mean()).rank(axis=1, pct=True)
        rep = prefix_consistency(entry, _panel())
        assert rep["error"] is None
        assert rep["ok"], rep

    def test_global_zscore_leak_caught(self):
        """Full-sample per-name mean/std uses the future at every interior row."""
        def entry(panel):
            px = panel["adj_close"].unstack("secid")
            return (px - px.mean()) / px.std()
        rep = prefix_consistency(entry, _panel())
        assert not rep["ok"]
        assert rep["n_mismatch"] > 0

    def test_negative_shift_leak_caught_by_replay(self):
        def entry(panel):
            px = panel["adj_close"].unstack("secid")
            return px.shift(-5) / px - 1.0
        rep = prefix_consistency(entry, _panel())
        assert not rep["ok"]

    def test_time_rank_leak_caught(self):
        """rank along the time axis places each bar inside the FULL history."""
        def entry(panel):
            px = panel["adj_close"].unstack("secid")
            return px.rank(axis=0, pct=True)
        rep = prefix_consistency(entry, _panel())
        assert not rep["ok"]


class TestStaticScan:
    def test_bfill_flagged(self):
        assert scan_source("F = px.bfill().rank(axis=1)")

    def test_helper_shift_negative_flagged(self):
        assert scan_source("F = SHIFT(px, -3)")

    def test_clean_source_unflagged(self):
        assert scan_source("F = RANK(px.shift(21) / px.shift(252) - 1.0)") == []

    def test_check_factor_code_end_to_end(self):
        code = ("import pandas as pd\n"
                "def entrypoint(panel):\n"
                "    px = panel['adj_close'].unstack('secid')\n"
                "    return (px - px.mean()) / px.std()\n")
        rep = check_factor_code(code, _panel())
        assert not rep["ok"]


class TestHelperGuards:
    def test_shift_negative_raises(self):
        px = pd.DataFrame(np.arange(20.0).reshape(10, 2))
        with pytest.raises(ValueError):
            helper.SHIFT(px, -1)
        with pytest.raises(ValueError):
            helper.DELTA(px, -1)

    def test_shift_positive_ok(self):
        px = pd.DataFrame(np.arange(20.0).reshape(10, 2))
        assert helper.SHIFT(px, 1).iloc[1, 0] == px.iloc[0, 0]


class TestNeweyWest:
    def test_nw_leq_iid_on_autocorrelated_series(self):
        rng = np.random.default_rng(3)
        x = np.zeros(600)
        for t in range(1, 600):
            x[t] = 0.6 * x[t - 1] + rng.normal()
        x = x + 0.15
        assert ic_tstat_nw(x) < ic_tstat_of(x)

    def test_nw_close_to_iid_on_white_noise(self):
        rng = np.random.default_rng(4)
        x = rng.normal(0.1, 1.0, 800)
        assert abs(ic_tstat_nw(x) - ic_tstat_of(x)) / abs(ic_tstat_of(x)) < 0.25


class TestAdfByName:
    def test_stationary_panel_passes(self):
        rng = np.random.default_rng(5)
        w = pd.DataFrame(rng.normal(0, 1, (400, 5)), columns=list("ABCDE"))
        rep = adf_by_name(w)
        assert rep["median_p"] < 0.05
        assert rep["frac_pass"] >= 0.8

    def test_random_walk_panel_fails(self):
        rng = np.random.default_rng(6)
        w = pd.DataFrame(np.cumsum(rng.normal(0, 1, (400, 5)), axis=0), columns=list("ABCDE"))
        rep = adf_by_name(w)
        assert rep["frac_pass"] <= 0.4
