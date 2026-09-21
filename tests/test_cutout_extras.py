"""Отчётные поля стадии 2 на вырезе (exp907_cv_cutout_evolution.md §4.3). Не гейты.

  * бутстрап по дырам: ресэмпл дыр целиком, интервал среднего IC;
  * leave-one-hole-out: t без каждой дыры, концентрация свидетельства в одной дыре;
  * обрезка краёв дыр: среднее IC без первых/последних k баров каждой дыры;
  * кризисные дыры: пометка по пересечению с объявленными окнами кризисов;
  * эффективное число факторов библиотеки по матрице рядов IC.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from factor_research import pool
from tests.test_cutout_battery import _hole_series, _index, _windows


class TestHoleBootstrap:
    def test_ci_brackets_the_mean_and_narrows_with_signal(self):
        rng = np.random.default_rng(21)
        w = _windows()
        s = _hole_series(rng, w, [0.03] * 9, sd=0.02)
        blocks = pool.window_blocks(s.index, w)
        ci = pool.hole_bootstrap_ci(s, blocks, n_boot=500, seed=1)
        assert ci["boot_n"] == 500
        assert ci["ic_ci_lo"] <= float(s.mean()) <= ci["ic_ci_hi"]
        assert ci["ic_ci_lo"] > 0.0          # сигнал есть во всех дырах — интервал выше нуля

    def test_mixed_signs_widen_the_interval_across_zero(self):
        rng = np.random.default_rng(22)
        w = _windows()
        s = _hole_series(rng, w, [0.05, -0.05] * 4 + [0.0], sd=0.005)
        ci = pool.hole_bootstrap_ci(s, pool.window_blocks(s.index, w), n_boot=500, seed=1)
        assert ci["ic_ci_lo"] < 0.0 < ci["ic_ci_hi"]

    def test_reproducible_with_seed(self):
        rng = np.random.default_rng(23)
        w = _windows()
        s = _hole_series(rng, w, [0.02] * 9)
        b = pool.window_blocks(s.index, w)
        a1 = pool.hole_bootstrap_ci(s, b, n_boot=200, seed=7)
        a2 = pool.hole_bootstrap_ci(s, b, n_boot=200, seed=7)
        assert a1 == a2


class TestLeaveOneHoleOut:
    def test_one_dominant_hole_shows_as_a_drop(self):
        rng = np.random.default_rng(24)
        w = _windows()
        s = _hole_series(rng, w, [0.0] * 8 + [0.30], sd=0.02)
        blocks = pool.window_blocks(s.index, w)
        lo = pool.leave_one_hole_out(s, blocks)
        assert len(lo["loo_tstat"]) == 9
        full = pool.ic_tstat_nw_blocks(s, blocks)
        assert lo["loo_min_tstat"] < 0.5 * full
        assert lo["loo_min_hole"] == 8

    def test_uniform_signal_is_robust(self):
        rng = np.random.default_rng(25)
        w = _windows()
        s = _hole_series(rng, w, [0.03] * 9, sd=0.02)
        blocks = pool.window_blocks(s.index, w)
        lo = pool.leave_one_hole_out(s, blocks)
        full = pool.ic_tstat_nw_blocks(s, blocks)
        assert lo["loo_min_tstat"] > 0.7 * full


class TestEdgeTrim:
    def test_signal_on_the_edges_only_vanishes_after_trim(self):
        rng = np.random.default_rng(26)
        w = _windows()
        s = _hole_series(rng, w, [0.0] * 9, sd=0.005)
        blocks = pool.window_blocks(s.index, w)
        v = s.values.copy()
        for b in blocks:                 # сигнал только на 2 крайних барах каждой дыры
            v[b[:2]] += 0.5
            v[b[-2:]] += 0.5
        s = pd.Series(v, index=s.index)
        out = pool.edge_trim_ic(s, blocks, trims=(0, 2, 5))
        assert out["ic_mean_trim0"] > 0.02
        assert abs(out["ic_mean_trim2"]) < 0.01
        assert abs(out["ic_mean_trim5"]) < 0.01

    def test_trim_larger_than_hole_gives_nan_not_crash(self):
        rng = np.random.default_rng(27)
        w = _windows(weeks=1)
        s = _hole_series(rng, w, [0.02] * 9)
        out = pool.edge_trim_ic(s, pool.window_blocks(s.index, w), trims=(0, 5))
        assert math.isnan(out["ic_mean_trim5"])


class TestCrisisTag:
    def test_overlapping_hole_is_tagged(self):
        rows = [{"start": "2020-04-13", "end": "2020-06-19"},
                {"start": "2017-07-17", "end": "2017-09-22"}]
        tagged = pool.tag_crisis_holes(rows)
        assert tagged[0]["crisis"] == "covid_2020"
        assert tagged[1]["crisis"] is None

    def test_default_crisis_windows_are_declared(self):
        names = {c["name"] for c in pool.CRISIS_WINDOWS}
        assert {"ruble_2014", "covid_2020", "war_2022"} <= names


class TestEffectiveFactors:
    def test_clones_count_as_one(self):
        rng = np.random.default_rng(28)
        base = rng.normal(0, 1, 400)
        mat = np.column_stack([base + rng.normal(0, 0.01, 400) for _ in range(5)])
        assert pool.effective_factors(mat) < 1.5

    def test_independent_columns_count_fully(self):
        rng = np.random.default_rng(29)
        mat = rng.normal(0, 1, (2000, 5))
        assert pool.effective_factors(mat) > 4.0

    def test_degenerate_inputs(self):
        assert math.isnan(pool.effective_factors(np.zeros((10, 1))))


class TestApplicabilityFloors:
    """Ниже объявленного числа блоков отчётные величины не считаются, а помечаются."""

    def test_bootstrap_needs_five_blocks(self):
        rng = np.random.default_rng(41)
        w = _windows(years=range(2014, 2018))            # K=4
        s = _hole_series(rng, w, [0.03] * 4, sd=0.02)
        ci = pool.hole_bootstrap_ci(s, pool.window_blocks(s.index, w), n_boot=200)
        assert ci["ic_ci_applicable"] is False and math.isnan(ci["ic_ci_lo"])
        assert "K=4" in ci["ic_ci_reason"]

    def test_loo_needs_three_blocks(self):
        rng = np.random.default_rng(42)
        w = _windows(years=[2014, 2015])
        s = _hole_series(rng, w, [0.03] * 2, sd=0.02)
        lo = pool.leave_one_hole_out(s, pool.window_blocks(s.index, w))
        assert lo["loo_applicable"] is False and lo["loo_tstat"] == []

    def test_nine_blocks_are_applicable(self):
        rng = np.random.default_rng(43)
        w = _windows()
        s = _hole_series(rng, w, [0.03] * 9, sd=0.02)
        b = pool.window_blocks(s.index, w)
        assert pool.hole_bootstrap_ci(s, b, n_boot=100)["ic_ci_applicable"] is True
        assert pool.leave_one_hole_out(s, b)["loo_applicable"] is True


class TestBookPnlDropTop:
    def test_top_bars_share(self):
        w = _windows()
        idx = _index()
        blocks = pool.window_blocks(idx, w)
        ret = pd.Series(0.0, index=idx)
        ret.iloc[blocks[0][3]] = 0.10          # одна большая «сделка»
        ret.iloc[blocks[4][5]] = 0.02
        out = pool.book_pnl_drop_top(ret, blocks, drop=(1, 3))
        assert out["book_bars_blocks"] == sum(len(b) for b in blocks)
        assert math.isclose(out["book_pnl_blocks"], 1.1 * 1.02 - 1.0)
        assert math.isclose(out["book_pnl_drop_top1"], 0.02)
        assert math.isclose(out["book_pnl_drop_top3"], 0.0)
        assert out["book_top1_share"] > 0.8

    def test_empty_blocks(self):
        out = pool.book_pnl_drop_top(pd.Series(dtype=float), [], drop=(1,))
        assert math.isnan(out["book_pnl_blocks"]) and out["book_bars_blocks"] == 0
