"""Батарея стадии 2 на вырезанных окнах (exp_907/908, docs/protocol/exp907_cv_cutout_evolution.md §4.2).

Единица независимости на вырезе — дыра. Проверяется, что:
  * HAC-дисперсия t-статистики считается внутри дыр и не заезжает за швы;
  * гейт «знак по дырам» считает долю дыр со знаком якоря и заменяет скользящее окно 63;
  * apply_cutout_battery переписывает поля отчёта и не трогает диагностику;
  * gate_regime_admit в режиме выреза требует hole_sign_pass и закрывается, если
    батарея не применена;
  * PBO принимает готовые блоки по дырам и сводит нечётное число блоков к чётному;
  * порог гейта «знак по дырам» — функция числа блоков (объявленный уровень alpha, порог
    из биномиального хвоста), а не доля; при K=9 и alpha=0.30 это прежние 6 из 9;
  * ниже границ применимости (K=1, K=2, блок короче полосы HAC) тест не считается и гейт
    закрывается, а не выдаёт число.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from factor_research import pool


def _index(start="2011-01-01", end="2022-12-31") -> pd.DatetimeIndex:
    return pd.bdate_range(start, end)


def _windows(years=range(2014, 2023), month=4, weeks=10):
    out = []
    for y in years:
        lo = pd.Timestamp(year=y, month=month, day=7)
        out.append((lo, lo + pd.offsets.Day(7 * weeks - 1)))
    return out


def _hole_series(rng, windows, per_hole_mean, *, rho=0.0, sd=0.05) -> pd.Series:
    """Ряд IC только на барах дыр: у каждой дыры своё среднее, внутри AR(1) с rho."""
    idx = _index()
    blocks = pool.window_blocks(idx, windows)
    vals, keep = [], []
    for b, mu in zip(blocks, per_hole_mean):
        n = len(b)
        e = rng.normal(0.0, sd, n)
        x = np.empty(n)
        x[0] = e[0]
        for i in range(1, n):
            x[i] = rho * x[i - 1] + e[i]
        vals.append(x + mu)
        keep.append(idx[b])
    return pd.Series(np.concatenate(vals), index=pd.DatetimeIndex(np.concatenate(
        [k.values for k in keep])))


class TestWindowBlocks:
    def test_positions_lie_inside_their_windows_and_do_not_overlap(self):
        idx = _index()
        blocks = pool.window_blocks(idx, _windows())
        assert len(blocks) == 9
        seen = set()
        for (lo, hi), b in zip(_windows(), blocks):
            assert ((idx[b] >= lo) & (idx[b] <= hi)).all()
            assert not (seen & set(b.tolist()))
            seen |= set(b.tolist())

    def test_empty_window_is_dropped(self):
        idx = _index("2014-01-01", "2014-12-31")
        blocks = pool.window_blocks(idx, _windows(years=[2014, 2015]))
        assert len(blocks) == 1


class TestBlockNeweyWest:
    def test_single_block_equals_flat_newey_west(self):
        rng = np.random.default_rng(1)
        s = pd.Series(rng.normal(0.01, 0.05, 400), index=_index()[:400])
        t_flat = pool.ic_tstat_nw(s)
        t_blk = pool.ic_tstat_nw_blocks(s, [np.arange(len(s))])
        assert math.isclose(t_flat, t_blk, rel_tol=1e-9)

    def test_pure_noise_has_small_t(self):
        rng = np.random.default_rng(2)
        w = _windows()
        s = _hole_series(rng, w, [0.0] * 9)
        t = pool.ic_tstat_nw_blocks(s, pool.window_blocks(s.index, w))
        assert abs(t) < 3.0

    def test_constant_signal_has_large_t(self):
        rng = np.random.default_rng(3)
        w = _windows()
        s = _hole_series(rng, w, [0.03] * 9)
        t = pool.ic_tstat_nw_blocks(s, pool.window_blocks(s.index, w))
        assert t > 5.0

    def test_within_hole_persistence_lowers_t_against_iid(self):
        rng = np.random.default_rng(4)
        w = _windows()
        s = _hole_series(rng, w, [0.02] * 9, rho=0.7)
        blocks = pool.window_blocks(s.index, w)
        t_hac = pool.ic_tstat_nw_blocks(s, blocks)
        t_iid = float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))
        assert 0 < t_hac < t_iid

    def test_lags_never_exceed_the_shortest_hole(self):
        # лаги HAC берутся по каждой дыре отдельно, поэтому не могут превысить её длину
        rng = np.random.default_rng(5)
        w = _windows(weeks=3)   # дыры по ~15 баров
        s = _hole_series(rng, w, [0.02] * 9, rho=0.9)
        blocks = pool.window_blocks(s.index, w)
        for b in blocks:
            assert pool.nw_lags_for(s.values[b]) <= len(b) - 2
        assert np.isfinite(pool.ic_tstat_nw_blocks(s, blocks))


class TestHoleSign:
    def test_seven_of_nine_positive(self):
        rng = np.random.default_rng(6)
        w = _windows()
        s = _hole_series(rng, w, [0.05] * 7 + [-0.05] * 2, sd=0.005)
        st = pool.hole_sign_stats(s, pool.window_blocks(s.index, w))
        assert st["hole_n"] == 9 and st["hole_sign_k"] == 9
        assert st["hole_sign_count"] == 7 and math.isclose(st["hole_sign_frac"], 7 / 9)
        assert st["hole_sign_s"] == 7 and math.isclose(st["hole_sign_p"], 2 * 46 / 512)
        assert st["hole_anchor"] == 1.0 and st["hole_sign_pass"] is True
        assert st["hole_sign_applicable"] is True
        assert len(st["hole_rows"]) == 9
        assert {"bars", "ic_mean", "ic_tstat_nw", "sign_ok", "start", "end"} <= set(st["hole_rows"][0])

    def test_threshold_comes_from_the_declared_alpha(self):
        rng = np.random.default_rng(7)
        w = _windows()
        s = _hole_series(rng, w, [0.05] * 6 + [-0.05] * 3, sd=0.005)   # ровно 6 из 9
        blocks = pool.window_blocks(s.index, w)
        # 6 из 9 при двустороннем хвосте стоит 0.508: объявленному 0.30 не соответствует
        assert pool.hole_sign_stats(s, blocks, alpha=0.30)["hole_sign_pass"] is False
        loose = pool.hole_sign_stats(s, blocks, alpha=0.51)
        assert loose["hole_sign_s"] == 6 and loose["hole_sign_pass"] is True
        strict = pool.hole_sign_stats(s, blocks, alpha=0.10)
        assert strict["hole_sign_s"] == 8 and strict["hole_sign_pass"] is False

    def test_threshold_moves_with_the_number_of_blocks(self):
        rng = np.random.default_rng(70)
        w5 = _windows(years=range(2014, 2019))                   # K=5 -> s=5
        s5 = _hole_series(rng, w5, [0.05] * 4 + [-0.05], sd=0.005)
        st5 = pool.hole_sign_stats(s5, pool.window_blocks(s5.index, w5))
        assert st5["hole_sign_s"] == 5 and st5["hole_sign_pass"] is False   # 4 из 5 мало
        w12 = _windows(years=range(2011, 2023))                  # K=12 -> s=9
        s12 = _hole_series(rng, w12, [0.05] * 8 + [-0.05] * 4, sd=0.005)
        st12 = pool.hole_sign_stats(s12, pool.window_blocks(s12.index, w12))
        assert st12["hole_sign_k"] == 12 and st12["hole_sign_s"] == 9
        assert st12["hole_sign_pass"] is False                   # 8 из 12 мало
        s12b = _hole_series(rng, w12, [0.05] * 9 + [-0.05] * 3, sd=0.005)
        assert pool.hole_sign_stats(s12b, pool.window_blocks(s12b.index, w12))[
            "hole_sign_pass"] is True

    def test_anchor_follows_the_overall_sign(self):
        rng = np.random.default_rng(8)
        w = _windows()
        s = _hole_series(rng, w, [-0.05] * 8 + [0.05], sd=0.005)
        st = pool.hole_sign_stats(s, pool.window_blocks(s.index, w))
        assert st["hole_anchor"] == -1.0
        assert math.isclose(st["hole_sign_frac"], 8 / 9)

    def test_fewer_than_two_holes_is_not_applicable_and_fails_closed(self):
        rng = np.random.default_rng(9)
        w = _windows(years=[2014])
        s = _hole_series(rng, w, [0.05], sd=0.005)
        st = pool.hole_sign_stats(s, pool.window_blocks(s.index, w))
        assert st["hole_sign_pass"] is False and st["hole_sign_applicable"] is False
        assert "K=1" in st["hole_sign_reason"]


def _rep(**over) -> dict:
    base = {"ic_tstat_nw": 4.0, "ic_pval_nw": 1e-4, "ic_pval_nw_one_sided": 5e-5,
            "ic_tstat_pass": True, "hlz_pass": True, "ic_sign": 1.0,
            "stability_pass": False, "admissible": False,
            "leak_ok": True, "stability_full_pass": True,
            "autocorr_pass": True, "sign_agreement_pass": True}
    base.update(over)
    return base


class TestApplyCutoutBattery:
    def test_rewrites_t_and_admissibility_and_keeps_flat_values(self):
        rng = np.random.default_rng(10)
        w = _windows()
        s = _hole_series(rng, w, [0.03] * 9, sd=0.02)
        rep = _rep()
        out = pool.apply_cutout_battery(rep, s, w, tstat_gate=2.0, hole_sign_alpha=0.30)
        assert out is rep
        assert rep["ic_tstat_nw_flat"] == 4.0 and rep["ic_pval_nw_flat"] == 1e-4
        assert rep["nw_mode"] == "within_holes"
        assert rep["ic_tstat_nw"] != 4.0
        assert rep["ic_tstat_pass"] is True and rep["hole_sign_pass"] is True
        # скользящее окно 63 остаётся полем, но допуск на него больше не смотрит
        assert rep["stability_pass"] is False
        assert rep["stability_roll_diagnostic_only"] is True
        assert rep["admissible"] is True

    def test_sign_split_blocks_admission(self):
        rng = np.random.default_rng(11)
        w = _windows()
        s = _hole_series(rng, w, [0.05] * 5 + [-0.05] * 4, sd=0.005)
        rep = pool.apply_cutout_battery(_rep(), s, w, tstat_gate=2.0, hole_sign_alpha=0.30)
        assert rep["hole_sign_pass"] is False
        assert rep["admissible"] is False

    def test_pvalue_is_two_sided_and_matches_t(self):
        from scipy.stats import norm
        rng = np.random.default_rng(12)
        w = _windows()
        s = _hole_series(rng, w, [-0.03] * 9, sd=0.02)
        rep = pool.apply_cutout_battery(_rep(), s, w, tstat_gate=2.0, hole_sign_alpha=0.30)
        t = rep["ic_tstat_nw"]
        assert rep["ic_sign"] == -1.0
        assert math.isclose(rep["ic_pval_nw"], 2 * (1 - norm.cdf(abs(t))), rel_tol=1e-9)


    def test_geometry_object_is_accepted(self):
        from foundation.block_geometry import BlockGeometry
        rng = np.random.default_rng(13)
        w = _windows()
        s = _hole_series(rng, w, [0.03] * 9, sd=0.02)
        rep = pool.apply_cutout_battery(_rep(), s, BlockGeometry.from_windows(w),
                                        tstat_gate=2.0)
        assert rep["hole_sign_k"] == 9 and rep["ic_tstat_applicable"] is True
        assert rep["block_n"] == 9 and rep["block_bars_min"] >= 45


class TestDegenerateGeometry:
    """Ниже границы применимости тест не считается, а гейт закрывается."""

    def test_single_block_closes_the_sign_gate(self):
        rng = np.random.default_rng(31)
        w = _windows(years=[2015])
        s = _hole_series(rng, w, [0.05], sd=0.005)
        rep = pool.apply_cutout_battery(_rep(), s, w, tstat_gate=2.0)
        assert rep["hole_sign_applicable"] is False and rep["hole_sign_pass"] is False
        assert rep["admissible"] is False
        assert pool.gate_regime_admit(rep, gates="ensemble", cutout=True) is False

    def test_two_blocks_cannot_reach_the_declared_level(self):
        """При K=2 «оба блока со знаком якоря» под нулём стоит 0.5: порог не существует."""
        rng = np.random.default_rng(32)
        w = _windows(years=[2015, 2016])
        s = _hole_series(rng, w, [0.05, 0.05], sd=0.005)
        rep = pool.apply_cutout_battery(_rep(), s, w, tstat_gate=2.0)
        assert rep["hole_sign_s"] is None and rep["hole_sign_applicable"] is False
        assert rep["hole_sign_pass"] is False and rep["admissible"] is False

    def test_three_blocks_need_every_sign(self):
        rng = np.random.default_rng(34)
        w = _windows(years=[2015, 2016, 2017])
        s = _hole_series(rng, w, [0.05, 0.05, 0.05], sd=0.005)
        rep = pool.apply_cutout_battery(_rep(), s, w, tstat_gate=2.0)
        assert rep["hole_sign_s"] == 3 and rep["hole_sign_pass"] is True
        s = _hole_series(rng, w, [0.05, 0.05, -0.05], sd=0.005)
        rep = pool.apply_cutout_battery(_rep(), s, w, tstat_gate=2.0)
        assert rep["hole_sign_pass"] is False

    def test_block_shorter_than_the_hac_floor_closes_the_t_gate(self):
        rng = np.random.default_rng(33)
        w = _windows(weeks=1)                             # ~5 баров в блоке
        s = _hole_series(rng, w, [0.5] * 9, sd=0.005)     # огромный сигнал, тест не применим
        rep = pool.apply_cutout_battery(_rep(), s, w, tstat_gate=2.0)
        assert rep["ic_tstat_applicable"] is False and rep["ic_tstat_pass"] is False
        assert math.isnan(rep["ic_tstat_nw"]) and rep["hlz_pass"] is False
        assert rep["admissible"] is False
        assert "короче" in rep["ic_tstat_reason"]
        assert pool.gate_regime_admit(rep, gates="ensemble", cutout=True) is False

    def test_pbo_needs_four_blocks(self):
        rng = np.random.default_rng(34)
        mat = rng.normal(0, 0.05, (150, 4))
        three = np.array_split(np.arange(150), 3)
        assert math.isnan(pool.pbo_cscv(mat, blocks=three, metric="mean"))
        app = pool.pbo_blocks_applicability(three)
        assert app["applicable"] is False and app["n_blocks_effective"] == 2
        four = np.array_split(np.arange(150), 4)
        assert np.isfinite(pool.pbo_cscv(mat, blocks=four, metric="mean"))
        assert pool.pbo_blocks_applicability(four)["applicable"] is True

    def test_pbo_short_blocks_not_applicable(self):
        rng = np.random.default_rng(35)
        mat = rng.normal(0, 0.05, (40, 3))
        blocks = np.array_split(np.arange(40), 8)          # по 5 баров
        assert math.isnan(pool.pbo_cscv(mat, blocks=blocks, metric="mean"))


class TestGateRegimeAdmitCutout:
    def test_default_contour_is_unchanged(self):
        rep = _rep(admissible=True, stability_pass=True)
        assert pool.gate_regime_admit(rep, gates="strong") is True
        assert pool.gate_regime_admit(rep, gates="ensemble") is True

    def test_cutout_requires_the_hole_gate_to_have_run(self):
        rep = _rep(admissible=True)      # батарея выреза не применялась
        assert pool.gate_regime_admit(rep, gates="strong", cutout=True) is False

    def test_cutout_admits_on_hole_sign_not_rolling_window(self):
        rep = _rep(admissible=True, hole_sign_pass=True, stability_pass=False)
        assert pool.gate_regime_admit(rep, gates="strong", cutout=True) is True
        rep = _rep(admissible=True, hole_sign_pass=False, stability_pass=True)
        assert pool.gate_regime_admit(rep, gates="strong", cutout=True) is False


class TestPboHoleBlocks:
    def _mat(self, rng, t=430, k=6):
        mat = rng.normal(0.0, 0.05, (t, k))
        mat[:, 0] += 0.03          # честно лучший столбец
        return mat

    def test_explicit_blocks_are_used_and_odd_count_is_merged(self):
        rng = np.random.default_rng(13)
        mat = self._mat(rng)
        blocks = np.array_split(np.arange(430), 9)
        v = pool.pbo_cscv(mat, blocks=blocks, metric="mean")
        assert 0.0 <= v <= 1.0
        assert v < 0.5

    def test_blocks_must_cover_rows_only_once(self):
        rng = np.random.default_rng(14)
        mat = self._mat(rng)
        bad = [np.arange(0, 100), np.arange(50, 150)]
        with pytest.raises(ValueError):
            pool.pbo_cscv(mat, blocks=bad, metric="mean")

    def test_window_blocks_feed_pbo(self):
        rng = np.random.default_rng(15)
        w = _windows()
        idx = _index()
        blocks = pool.window_blocks(idx, w)
        rows = np.concatenate(blocks)
        mat = self._mat(rng, t=len(rows))
        local = pool.window_blocks(idx[rows], w)
        assert sum(len(b) for b in local) == len(rows)
        assert 0.0 <= pool.pbo_cscv(mat, blocks=local, metric="mean") <= 1.0
