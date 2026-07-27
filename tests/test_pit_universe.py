"""Point-in-time universe leak (2026-07-24) and fit/unseen window separation.

The leak: a factor that fills structural NaNs after unstack (`unstack('secid').fillna(0)`)
drops a not-yet-listed name into PAST cross-sections, so the rank of the live names depends
on which names list in the FUTURE. The prefix-replay must catch it, a NaN-keeping factor must
pass, and validate.pit_fill_fraction must separate the two. Boundaries must stay contiguous
(train ends -> val begins next day) and the fit window must never leak past its cut.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "alpha_factors"))

from factor_research.leakcheck import prefix_consistency
from validate import pit_fill_fraction  # noqa: E402  (alpha_factors on path above)
from foundation import splits as S  # noqa: E402


def _panel_late_lister(n_bars: int = 300, n_names: int = 8, late_at: int = 275,
                       seed: int = 11) -> pd.DataFrame:
    """Daily panel where the LAST name only starts trading at bar `late_at` (an IPO after
    the 0.8 prefix cut at bar 240): before that bar it has no rows, so it unstacks to NaN."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2015-01-05", periods=n_bars, freq="B")
    cols = [f"S{i}" for i in range(n_names)]
    px = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.02, (n_bars, n_names)), axis=0)),
                      index=dates, columns=cols)
    ret = px.pct_change()
    # the late lister: blank out every bar before `late_at` (structurally absent = no row)
    px.iloc[:late_at, -1] = np.nan
    ret.iloc[:late_at, -1] = np.nan
    long_px = px.stack()
    long_ret = ret.stack()
    long_px.index.names = long_ret.index.names = ["begin", "secid"]
    return pd.DataFrame({"adj_close": long_px, "close": long_px, "ret": long_ret}).sort_index()


class TestPointInTimeLeak:
    def test_cross_sectional_fillna_leak_is_caught(self):
        """unstack(...).fillna(0) then RANK leaks the future-listed name into past ranks."""
        def entry(panel):
            r = panel["ret"].unstack("secid").fillna(0)      # <-- the leak
            return r.rolling(20, min_periods=10).mean().rank(axis=1, pct=True)
        rep = prefix_consistency(entry, _panel_late_lister())
        assert rep["error"] is None, rep
        assert not rep["ok"], "fillna-phantom factor must FAIL the prefix replay"
        assert rep["n_mismatch"] > 0

    def test_nan_keeping_factor_passes(self):
        """Same factor without the cross-sectional fillna is point-in-time clean."""
        def entry(panel):
            r = panel["ret"].unstack("secid")                # keep NaN
            return r.rolling(20, min_periods=10).mean().rank(axis=1, pct=True)
        rep = prefix_consistency(entry, _panel_late_lister())
        assert rep["error"] is None, rep
        assert rep["ok"], f"NaN-keeping factor must PASS: {rep}"
        assert rep["max_abs_diff"] == 0.0 or rep["max_abs_diff"] < 1e-9


class TestPitFillFraction:
    def test_clean_factor_zero_fraction(self):
        listed = pd.DataFrame([[True, True], [True, False], [False, False]])
        factor = pd.DataFrame([[0.1, 0.2], [0.3, np.nan], [np.nan, np.nan]])
        assert pit_fill_fraction(factor, listed) == 0.0

    def test_phantom_fill_high_fraction(self):
        listed = pd.DataFrame([[True, True], [True, False], [False, False]])
        factor = pd.DataFrame([[0.1, 0.2], [0.3, 0.0], [0.0, 0.0]])  # filled non-live cells
        # 3 non-listed cells, all finite -> fraction 1.0
        assert pit_fill_fraction(factor, listed) == 1.0

    def test_no_nonlive_cells_returns_zero(self):
        listed = pd.DataFrame([[True, True], [True, True]])
        factor = pd.DataFrame([[0.1, 0.2], [0.3, 0.4]])
        assert pit_fill_fraction(factor, listed) == 0.0


class TestStaticFillnaGuard:
    """The dominant leak idiom is caught statically at evolution time; benign fills are not."""

    def test_numeric_constant_fill_flagged(self):
        from factor_research.leakcheck import scan_source
        assert scan_source("r = panel['ret'].unstack('secid').fillna(0)")
        assert scan_source("x = a.fillna(0.0)")
        assert scan_source("x = a.fillna(1e-9)")
        assert scan_source("x = a.fillna(-1)")
        assert scan_source("x = a.fillna(.5)")

    def test_non_numeric_fill_not_flagged_by_this_pattern(self):
        # ffill/bfill-by-method and series fills are not the numeric-constant idiom;
        # a genuine global-stat fill (a.mean()) is caught by the behavioral replay, not here.
        from factor_research.leakcheck import LOOKAHEAD_PATTERNS
        import re
        pat = re.compile(r"\.fillna\s*\(\s*[-+]?\.?\d")
        assert not pat.search("x = a.ffill()")
        assert not pat.search("x = a.fillna(a.mean())")
        assert not pat.search("x = a.fillna(method='ffill')")


class TestBoundaries:
    def test_train_val_test_contiguous_no_overlap(self):
        day = pd.Timedelta(days=1)
        assert S.TRAIN_END + day == S.VAL_START      # val begins the day after train ends
        assert S.VAL_END + day == S.TEST_START        # test begins the day after val ends
        assert S.V1_END + day == S.V2_START           # V1|V2 split contiguous
        assert S.TRAIN_END < S.VAL_START              # no train/val overlap
        assert S.VAL_END < S.TEST_START               # no val/test overlap

    def test_gate_window_is_disjoint_from_fit_span(self):
        # the stage-2 gate window must sit on years the fitness (fit span) never saw
        assert S.GATE_START > S.TRAIN_END
        assert S.GATE_START >= S.VAL_START
        assert S.SIM_START <= S.TRAIN_END
