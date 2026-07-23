"""Unit tests for scripts/plot_ic_decay.py (Plan 05-07, IC decay tool).

Synthetic wide frames with a factor of known predictive structure: the factor
equals the return it is allowed to earn (shift by skip+1 bars), so RankIC at
horizon 1 must be ~1 and fade at long horizons. Also checks the Newey-West
band construction, span slicing (warmup exclusion), the fit/select splice of
daily IC series, and that every figure function writes a non-empty file.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import plot_ic_decay as pid  # noqa: E402
import tk_postproc as tk  # noqa: E402

from foundation.eval_protocol import EVAL_PROTOCOL  # noqa: E402

SKIP = EVAL_PROTOCOL.ic_skip_bars  # 1 under the T+1-close protocol


def _wide(n_days=90, n_names=12, start="2018-01-01", seed=11):
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, periods=n_days, freq="B")
    cols = [f"S{i}" for i in range(n_names)]
    ret = pd.DataFrame(rng.normal(0, 0.02, size=(n_days, n_names)),
                       index=dates, columns=cols)
    return ret


class TestNwSe:
    def test_positive_finite(self):
        rng = np.random.default_rng(5)
        s = pd.Series(rng.normal(0.02, 0.1, size=300))
        se = pid.nw_se(s)
        assert np.isfinite(se) and se > 0

    def test_short_series_nan(self):
        assert np.isnan(pid.nw_se(pd.Series([0.1, 0.2, 0.3])))

    def test_autocorrelated_series_wider_than_iid(self):
        rng = np.random.default_rng(6)
        eps = rng.normal(0, 0.1, size=500)
        ar = np.zeros(500)
        for i in range(1, 500):
            ar[i] = 0.8 * ar[i - 1] + eps[i]
        s = pd.Series(ar)
        naive = s.std(ddof=1) / np.sqrt(len(s))
        assert pid.nw_se(s) > naive


class TestDecayTable:
    def _perfect_pair(self):
        """Factor = the return earned at horizon 1 -> RankIC(h=1) == 1."""
        target = _wide()
        factor = target.shift(-(SKIP + 1))
        return factor, target

    def test_h1_ic_is_one(self):
        factor, target = self._perfect_pair()
        tbl = pid.decay_table(factor, target, (1, 5, 20))
        assert tbl.loc[1, "mean"] == pytest.approx(1.0, abs=1e-9)
        assert abs(tbl.loc[20, "mean"]) < 0.5

    def test_band_contains_mean(self):
        factor, target = self._perfect_pair()
        tbl = pid.decay_table(factor, target, (1, 5, 10))
        ok = tbl.dropna(subset=["mean"])
        assert (ok["lo"] <= ok["mean"] + 1e-12).all()
        assert (ok["hi"] >= ok["mean"] - 1e-12).all()
        assert (tbl["n"] > 0).any()

    def test_span_restricts_bars(self):
        factor, target = self._perfect_pair()
        full = pid.decay_table(factor, target, (1,))
        span = (pd.Timestamp("2018-02-01"), pd.Timestamp("2018-03-01"))
        cut = pid.decay_table(factor, target, (1,), span=span)
        assert 0 < cut.loc[1, "n"] < full.loc[1, "n"]


class TestSplicedDailyIcs:
    def test_no_duplicate_dates_and_span_bounds(self):
        # FIT frames live in 2021 (FIT ends 2021-12-31), SELECT frames overlap the
        # 2021 tail (warmup) + 2022 (SELECT starts 2022-01-01, the 2026-07-23 scheme)
        tgt_fit = _wide(120, start="2021-05-01", seed=1)
        f_fit = tgt_fit.shift(-(SKIP + 1))
        tgt_sel = _wide(120, start="2021-11-01", seed=2)
        f_sel = tgt_sel.shift(-(SKIP + 1))
        ics = pid.spliced_daily_ics(f_fit, tgt_fit, f_sel, tgt_sel)
        assert not ics.index.duplicated().any()
        fit_part = ics[ics.index <= tk.FIT_SPAN[1]]
        sel_part = ics[ics.index >= tk.SELECT_SPAN[0]]
        assert len(fit_part) > 0 and len(sel_part) > 0
        # the select series' 2021 tail (warmup dates) must NOT leak into the splice:
        # the fit series ends in October 2021, so November-December 2021 bars could
        # only come from the select frames
        leak = ics[(ics.index > pd.Timestamp("2021-10-25"))
                   & (ics.index < tk.SELECT_SPAN[0])]
        assert leak.empty


class TestFigures:
    def _tables(self):
        target = _wide()
        factor = target.shift(-(SKIP + 1))
        tbl = pid.decay_table(factor, target, (1, 5, 10))
        return tbl

    def test_fig_ic_decay_written(self, tmp_path):
        tbl = self._tables()
        out = tmp_path / "ic_decay_test.png"
        pid.fig_ic_decay("abcd1234", tbl, tbl, out, research_only=True)
        assert out.stat().st_size > 0

    def test_fig_ic_decay_all_written(self, tmp_path):
        tbl = self._tables()
        out = tmp_path / "ic_decay_all.png"
        pid.fig_ic_decay_all({"abcd1234": tbl, "ef567890": tbl}, out,
                             pool_pbo=0.21)
        assert out.stat().st_size > 0

    def test_fig_stability_with_row(self, tmp_path):
        idx = pd.date_range("2019-01-01", periods=300, freq="B")
        ics = pd.Series(np.random.default_rng(4).normal(0.02, 0.1, 300), index=idx)
        row = {"ic_tstat_nw": 3.42, "deflated_sharpe": 0.97,
               "ic_year_sign_frac_full": 0.83, "ic_roll_pos_frac_full": 0.71,
               "rank_autocorr": 0.95, "leak_ok": True, "admissible": True}
        out = tmp_path / "stability_test.png"
        pid.fig_stability("abcd1234", ics, row, out)
        assert out.stat().st_size > 0

    def test_fig_stability_without_stage2(self, tmp_path):
        idx = pd.date_range("2019-01-01", periods=120, freq="B")
        ics = pd.Series(np.random.default_rng(9).normal(0, 0.1, 120), index=idx)
        out = tmp_path / "stability_none.png"
        pid.fig_stability("abcd1234", ics, None, out, research_only=True)
        assert out.stat().st_size > 0


class TestStage2Card:
    def test_full_row_wording(self):
        row = {"ic_tstat_nw": 3.4, "deflated_sharpe": 0.9,
               "ic_year_sign_frac_full": 0.8, "ic_roll_pos_frac_full": 0.7,
               "rank_autocorr": 0.95, "leak_ok": True, "admissible": False}
        lines = "\n".join(pid._stage2_card_lines(row))
        assert "Ньюи-Уэста" in lines and "не пройден" in lines
        assert "нарушений не найдено" in lines

    def test_missing_row(self):
        lines = "\n".join(pid._stage2_card_lines(None))
        assert "stage-2" in lines and "недоступен" in lines

    def test_missing_fields_do_not_crash(self):
        lines = "\n".join(pid._stage2_card_lines({"admissible": True}))
        assert "нет данных" in lines and "пройден" in lines


class TestEnvironmentDiscipline:
    def test_import_does_not_set_target_mode(self):
        """setdefault живёт в main(): импорт модуля не меняет окружение."""
        import importlib
        import os
        saved = os.environ.pop("ALPHA_TARGET_MODE", None)
        try:
            importlib.reload(pid)
            assert "ALPHA_TARGET_MODE" not in os.environ
        finally:
            if saved is not None:
                os.environ["ALPHA_TARGET_MODE"] = saved
