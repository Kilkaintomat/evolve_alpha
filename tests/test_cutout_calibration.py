"""Калибровка батареи выреза: размер теста под нулём и оси дат, а не только тип возврата.

Прежние тесты стадии 2 проверяют, что функция возвращает число нужного вида. Ни один из
них не ловит ошибку калибровки: гейт может пропускать половину чистого шума и остаться
зелёным. Здесь проверяется то, что делает величину статистикой:

  * знак по дырам — фактическая доля ложных срабатываний под нулём против объявленного
    alpha (якорь выбирается по тем же данным, поэтому хвост двусторонний);
  * BH — устойчивость к нефинитному p (sorted с NaN оставляет список несортированным) и
    инвариант «BH не мягче индивидуального порога того же уровня»;
  * Spearman — ранги присваиваются ПОСЛЕ пересечения доступных пар, иначе это Pearson
    двух неполных наборов рангов;
  * цель — сдвиг идёт по полной торговой оси, а не по склейке дыр; иначе последние бары
    дыры сравниваются с доходностью следующей дыры, то есть следующего года;
  * автокорреляция — лаг-1 не берётся через шов между дырами;
  * реестр проверок — применимость печатается по фактической геометрии счёта, а не по
    объявленной, иначе отчёт называет применимым тест, вернувший nan;
  * HAC внутри дыр — характеризационный тест фактического размера при известной
    автокорреляции; он фиксирует антиконсервативность, а не маскирует её.

Симуляции идут с фиксированным seed. Допуски выбраны с запасом к MC-ошибке: при
N=4000 стандартная ошибка частоты 0.05 равна 0.0034, частоты 0.18 — 0.0061.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from factor_research import gate_registry as gr
from factor_research import pool
from tests.test_cutout_battery import _index, _windows

N_MC = 4000
SEED_MC = 917031


def _null_ic(rng, n: int, rho: float = 0.0, sd: float = 0.05) -> np.ndarray:
    """Стационарный AR(1) с нулевым средним: ряд IC под H0."""
    if rho == 0.0:
        return rng.normal(0.0, sd, n)
    e = rng.normal(0.0, sd * math.sqrt(1.0 - rho ** 2), n)
    x = np.empty(n)
    x[0] = rng.normal(0.0, sd)
    for t in range(1, n):
        x[t] = rho * x[t - 1] + e[t]
    return x


def _null_series(rng, windows, rho: float = 0.0, sd: float = 0.05) -> pd.Series:
    """Ряд IC под нулём только на барах дыр."""
    idx = _index()
    mask = np.zeros(len(idx), dtype=bool)
    for lo, hi in windows:
        mask |= (idx >= lo) & (idx <= hi)
    sub = idx[mask]
    return pd.Series(_null_ic(rng, len(sub), rho=rho, sd=sd), index=sub)


class TestHoleSignNullSize:
    """Якорь знака выбирается по тем же дырам, поэтому уровень двусторонний."""

    def test_threshold_bounds_the_two_sided_tail(self):
        s, p = gr.sign_threshold(9, 0.30)
        assert s == 7
        assert p == pytest.approx(2.0 * (46 / 512))       # 2 * P(Bin(9,1/2) >= 7)
        assert p <= 0.30
        s_prev, p_prev = gr.sign_threshold(9, 0.51)
        assert s_prev == 6 and p_prev == pytest.approx(2.0 * (130 / 512))

    def test_false_positive_rate_under_the_null_respects_alpha(self):
        rng = np.random.default_rng(SEED_MC)
        w = _windows()
        passed = 0
        for _ in range(N_MC):
            s = _null_series(rng, w)
            blocks = pool.window_blocks(s.index, w)
            passed += bool(pool.hole_sign_stats(s, blocks, alpha=0.30)["hole_sign_pass"])
        freq = passed / N_MC
        # до правки здесь около 0.48: порог 6 из 9 считался по одностороннему хвосту
        assert freq <= 0.30, f"гейт знака пропускает {freq:.3f} чистого шума при alpha=0.30"
        assert freq > 0.05, f"гейт знака стал глухим: {freq:.3f}"


class TestBhFdrIsRobustToNaN:
    def _pvals(self, n=200, seed=3):
        rng = np.random.default_rng(seed)
        return {f"f{i}": float(v) for i, v in enumerate(rng.uniform(0, 1, n))}

    def _with_nan_in_the_middle(self, p: dict) -> dict:
        """nan в СЕРЕДИНЕ порядка обхода словаря: именно так он лежал в exp_905/908.

        В конце списка nan безвреден — сравнения с ним ложны, и он остаётся на месте.
        В середине Timsort разваливает список на два отсортированных сегмента, и второй
        начинается с самых маленьких p, то есть BH идёт по перемешанному порядку.
        """
        items = list(p.items())
        cut = len(items) // 4
        out = dict(items[:cut])
        out["broken"] = float("nan")
        out.update(items[cut:])
        return out

    def test_one_nan_does_not_change_the_kept_set(self):
        p = self._pvals()
        clean = pool.bh_fdr(p, q=0.15, m=1840)
        with_nan = pool.bh_fdr(self._with_nan_in_the_middle(p), q=0.15, m=1840)
        assert with_nan == clean, "нефинитное p меняет множество прошедших BH"

    def test_a_single_nan_cannot_admit_a_large_p(self):
        """Боевой симптом: при одном nan проходили 152 из 481, среди них p=0.979."""
        rng = np.random.default_rng(17)
        p = {f"f{i}": float(v) for i, v in enumerate(rng.uniform(0, 1, 480))}
        p["winner"] = 7.9e-05
        keep = pool.bh_fdr(self._with_nan_in_the_middle(p), q=0.15, m=1840)
        assert keep == pool.bh_fdr(p, q=0.15, m=1840)
        assert "winner" in keep and len(keep) <= 5
        assert max(p[f] for f in keep) < 1e-3

    def test_nan_stays_in_the_family_denominator(self):
        """Выброшенное p не должно тихо уменьшать множественность."""
        p = {f"f{i}": 0.001 * (i + 1) for i in range(40)}
        keep = pool.bh_fdr(p, q=0.10)
        p_nan = dict(p, broken=float("nan"))
        keep_nan = pool.bh_fdr(p_nan, q=0.10)
        assert keep_nan <= keep

    def test_never_looser_than_the_individual_threshold(self):
        """BH при m >= n не может пропустить p выше q: инвариант ступени."""
        p = self._pvals(n=400, seed=11)
        p["broken"] = float("nan")
        keep = pool.bh_fdr(p, q=0.15, m=1840)
        assert all(p[f] <= 0.15 for f in keep)


class TestSpearmanUsesTheCommonMask:
    def test_ranks_are_taken_after_intersecting(self):
        from factor_research.ic_metrics import _xs_corr
        cols = [f"S{i}" for i in range(6)]
        idx = pd.bdate_range("2021-01-04", periods=3)
        a = pd.DataFrame([[1.0, 2, 3, 4, 5, 6]] * 3, index=idx, columns=cols)
        b = a.copy()
        # у цели нет одного СРЕДНЕГО имени: порядок остальных совпадает полностью, то есть
        # Spearman на общих наблюдениях равен единице. Пропуск с края был бы аффинным
        # сдвигом рангов и ошибки не показал бы
        b["S2"] = np.nan
        got = _xs_corr(a, b, method="spearman", min_names=3)
        assert got.notna().all()
        assert got.iloc[0] == pytest.approx(1.0), (
            "ранги присвоены до пересечения: это Pearson двух неполных наборов рангов")

    def test_pearson_path_is_untouched(self):
        from factor_research.ic_metrics import _xs_corr
        rng = np.random.default_rng(4)
        idx = pd.bdate_range("2021-01-04", periods=5)
        cols = [f"S{i}" for i in range(8)]
        a = pd.DataFrame(rng.normal(0, 1, (5, 8)), index=idx, columns=cols)
        b = pd.DataFrame(rng.normal(0, 1, (5, 8)), index=idx, columns=cols)
        b.iloc[2, 3] = np.nan
        got = _xs_corr(a, b, method="pearson", min_names=3)
        expect = a.where(b.notna()).corrwith(b.where(a.notna()), axis=1)
        pd.testing.assert_series_equal(got, expect, check_names=False)


class TestForwardTargetDoesNotCrossSeams:
    def test_shift_runs_on_the_full_axis(self):
        from foundation.eval_protocol import EVAL_PROTOCOL, forward_target
        idx = pd.bdate_range("2021-01-04", periods=60)
        cols = ["A", "B"]
        target = pd.DataFrame(np.arange(len(idx) * 2, dtype=float).reshape(-1, 2),
                              index=idx, columns=cols)
        holes = [idx[5:15], idx[40:50]]
        dates = pd.DatetimeIndex(np.concatenate([h.values for h in holes]))
        fwd = forward_target(target, dates)
        k = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
        full = target.shift(-k)
        pd.testing.assert_frame_equal(fwd, full.reindex(dates))
        # последний бар первой дыры смотрит в свой собственный завтрашний день, а не в
        # первый бар второй дыры (год спустя в боевой геометрии)
        last_of_hole = holes[0][-1]
        assert fwd.loc[last_of_hole, "A"] == target.loc[idx[14 + k], "A"]

    def test_gate_report_takes_an_already_shifted_target(self):
        import inspect
        sig = inspect.signature(pool.factor_gate_report)
        assert "fwd_wide" in sig.parameters
        assert "resid_wide" not in sig.parameters


class TestAutocorrDoesNotCrossSeams:
    def test_previous_bar_comes_from_the_caller(self):
        from factor_research.ic_metrics import factor_autocorr
        idx = pd.bdate_range("2021-01-04", periods=40)
        cols = [f"S{i}" for i in range(6)]
        rng = np.random.default_rng(5)
        full = pd.DataFrame(rng.normal(0, 1, (len(idx), len(cols))), index=idx, columns=cols)
        dates = pd.DatetimeIndex(np.concatenate([idx[2:10].values, idx[25:33].values]))
        glued = full.reindex(dates)
        prev = full.shift(1).reindex(dates)
        # шов: первый бар второй дыры получил бы последний бар первой
        glued_prev = glued.shift(1)
        assert not glued_prev.loc[dates[8]].equals(prev.loc[dates[8]])
        seamed = factor_autocorr(glued)
        honest = factor_autocorr(glued, prev=prev)
        assert seamed != pytest.approx(honest)

    def test_blanked_rows_drop_out_of_the_average(self):
        from factor_research.ic_metrics import factor_autocorr
        idx = pd.bdate_range("2021-01-04", periods=30)
        cols = [f"S{i}" for i in range(6)]
        rng = np.random.default_rng(6)
        full = pd.DataFrame(rng.normal(0, 1, (len(idx), len(cols))), index=idx, columns=cols)
        prev = full.shift(1)
        prev.iloc[0] = np.nan
        dropped = prev.copy()
        dropped.iloc[7] = np.nan
        assert factor_autocorr(full, prev=prev) != pytest.approx(
            factor_autocorr(full, prev=dropped))


class TestIcMatrixKeepsTheGeometry:
    """Отбор колонок по покрытию вместо пересечения строк по всем колонкам."""

    def _paths(self, w, n_good=6):
        idx = _index()
        mask = np.zeros(len(idx), dtype=bool)
        for lo, hi in w:
            mask |= (idx >= lo) & (idx <= hi)
        dates = idx[mask]
        rng = np.random.default_rng(2)
        paths = {f"g{i}": pd.Series(rng.normal(0, 0.05, len(dates)), index=dates)
                 for i in range(n_good)}
        return dates, paths

    def test_one_holey_column_no_longer_destroys_the_window(self):
        w = _windows()
        dates, paths = self._paths(w)
        blocks = pool.window_blocks(dates, w)
        # колонка, у которой пропуски собраны в одной дыре: по СРЕДНЕМУ покрытию она
        # проходит (теряет около 11% окна), а блок обнуляет целиком
        bad = pd.Series(0.01, index=dates)
        bad.iloc[blocks[3]] = np.nan
        paths["bad"] = bad
        mat, info = pool.ic_matrix_for_blocks(paths, dates, blocks, coverage_min=0.90)
        assert "bad" not in mat.columns and info["cols_dropped"] == 1
        assert info["rule"] == "per_block"
        # строки не пересекались: геометрия блоков цела
        assert len(mat) == len(dates)
        bars = [len(b) for b in pool.window_blocks(mat.index, w)]
        assert len(bars) == 9 and min(bars) >= 40

    def test_pbo_is_finite_on_the_kept_matrix(self):
        w = _windows()
        dates, paths = self._paths(w, n_good=8)
        blocks = pool.window_blocks(dates, w)
        mat, _ = pool.ic_matrix_for_blocks(paths, dates, blocks, coverage_min=0.90)
        v = pool.pbo_cscv(mat.values, blocks=pool.window_blocks(mat.index, w),
                          metric="mean")
        assert np.isfinite(v) and 0.0 <= v <= 1.0

    def test_scattered_gaps_survive_and_stay_nan_tolerant(self):
        """Редкие одиночные пропуски колонку не выбрасывают, а средние их переживают."""
        w = _windows()
        dates, paths = self._paths(w)
        blocks = pool.window_blocks(dates, w)
        rng = np.random.default_rng(9)
        holey = pd.Series(rng.normal(0, 0.05, len(dates)), index=dates)
        holey.iloc[rng.choice(len(dates), size=len(dates) // 50, replace=False)] = np.nan
        paths["sparse"] = holey
        mat, info = pool.ic_matrix_for_blocks(paths, dates, blocks, coverage_min=0.90)
        assert "sparse" in mat.columns and info["cols_dropped"] == 0
        assert mat["sparse"].isna().any()
        v = pool.pbo_cscv(mat.values, blocks=pool.window_blocks(mat.index, w),
                          metric="mean")
        assert np.isfinite(v)


class TestRegistryReportsRealApplicability:
    def test_override_wins_over_the_declared_geometry(self):
        params = {"tstat_gate": 2.0, "fdr_q": 0.15, "hole_sign_alpha": 0.30}
        rows = gr.roles_table("strong", True, params, n_blocks=9, min_block_bars=47,
                              override={"pbo_cscv": (6, 6)})
        pbo = next(r for r in rows if r["id"] == "pbo_cscv")
        assert pbo["applicable"] is False
        assert "6" in pbo["reason"]
        # остальные проверки продолжают читать объявленную геометрию
        hac = next(r for r in rows if r["id"] == "ic_tstat_nw")
        assert hac["applicable"] is True


class TestHacNullSizeIsCharacterised:
    """Фактический размер блочного HAC-t при известной автокорреляции.

    Не гейт качества: тест фиксирует числа, чтобы правка полосы или центровки не прошла
    молча. Измеренный лаг-1 рядов IC архива exp_905 — медиана +0.017, то есть рабочая
    точка ближе к iid, чем к AR(0.4).
    """

    @pytest.mark.parametrize("rho,lo,hi", [(0.0, 0.0015, 0.0045), (0.2, 0.0030, 0.0070)])
    def test_tail_frequency_at_three(self, rho, lo, hi):
        rng = np.random.default_rng(SEED_MC)
        w = _windows()
        hits = 0
        for _ in range(N_MC):
            s = _null_series(rng, w, rho=rho)
            blocks = pool.window_blocks(s.index, w)
            hits += abs(pool.ic_tstat_nw_blocks(s, blocks)) >= 3.0
        freq = hits / N_MC
        assert lo <= freq <= hi, f"rho={rho}: P(|t|>=3) = {freq:.4f}, номинал 0.0027"
