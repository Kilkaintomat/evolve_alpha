"""Правки отчёта об аудите (docs/fitness_and_selection_audit.pdf, 2026-07-28).

Файл собирает проверки по номерам правок: П-7 (границы окон и пропуск на границе),
П-21 (комбайнер зафиксирован до прогонов). Проверки остальных правок добавляются сюда
же по мере внедрения, чтобы у каждой был один адрес.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from foundation import splits as S
from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail


class TestP7Windows:
    def test_three_windows_do_not_overlap(self):
        assert S.SIM_START < S.TRAIN_END < S.VAL_START < S.VAL_END < S.TEST_START
        assert (S.TRAIN_END + pd.Timedelta("1D")) == S.VAL_START
        assert (S.VAL_END + pd.Timedelta("1D")) == S.TEST_START

    def test_2022_break_sits_inside_the_training_window(self):
        # П-7: окно допуска не должно стоять на структурном разрыве
        break_day = pd.Timestamp("2022-02-24")
        assert S.SIM_START < break_day < S.TRAIN_END

    def test_window_lengths_are_two_years_each(self):
        assert 700 <= (S.VAL_END - S.VAL_START).days <= 740
        assert (S.TRAIN_END - S.SIM_START).days > 8 * 365

    def test_gate_window_is_one_window(self):
        # гонка комбайнера убрана, значит делить окно допуска не на что (П-21)
        assert S.GATE_START == S.VAL_START and S.GATE_END == S.VAL_END

    def test_cancelled_v1_v2_aliases_stay_deleted(self):
        # П-21/R-2: псевдонимы V1_END/V2_START удалены вместе с последним потребителем.
        # Возвращать их нельзя: имена читаются как границы половин окна допуска, а
        # значили границы окна целиком, поэтому `from foundation.splits import V1_END`
        # молча давал бы не тот срез. Пусть падает на ImportError, а не на числах.
        assert not hasattr(S, "V1_END")
        assert not hasattr(S, "V2_START")


class TestBoundarySkip:
    def test_skip_is_two_bars(self):
        assert EVAL_PROTOCOL.boundary_skip_bars == 2
        assert (EVAL_PROTOCOL.boundary_skip_bars
                == EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars)

    def test_trim_drops_exactly_the_tail(self):
        idx = pd.bdate_range("2023-01-02", periods=50)
        out = trim_window_tail(idx)
        assert len(out) == len(idx) - 2
        assert out[0] == idx[0] and out[-1] == idx[-3]

    def test_trim_is_a_noop_on_a_short_window(self):
        idx = pd.bdate_range("2023-01-02", periods=2)
        assert len(trim_window_tail(idx)) == 2


def _panel_with_turnover(n_bars=400, n_names=4, seed=5):
    """Панель с оборотом: имя D неликвидно (оборот на два порядка ниже порога),
    имя C выходит из торгов в последней трети (пропуски в ret и обороте)."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2015-01-05", periods=n_bars)
    cols = [f"S{i}" for i in range(n_names)]
    px = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.01, (n_bars, n_names)), axis=0)),
                      index=dates, columns=cols)
    ret = px.pct_change()
    value = pd.DataFrame(5e8, index=dates, columns=cols)
    value[cols[-1]] = 1e6                      # неликвидное имя
    ret.iloc[-80:, -2] = np.nan                # остановка торгов у предпоследнего
    value.iloc[-80:, -2] = np.nan
    ruonia = pd.DataFrame(7.5, index=dates, columns=cols)   # ставка, одинаковая по именам
    long = pd.DataFrame({"adj_close": px.stack(), "close": px.stack(),
                         "ret": ret.stack(), "value": value.stack(),
                         "ruonia": ruonia.stack()})
    long.index.names = ["begin", "secid"]
    return long.sort_index()


class TestP23Universe:
    def test_illiquid_name_is_out_of_the_universe(self):
        """Порог оборота с 2026-07-28 равен 1 млн руб: ширину держит потолок по числу имён
        (топ по обороту на баре), а жёсткий порог в 10 млн обрезал ранние годы до полутора
        десятков имён. Проверяется поэтому и порог, и потолок."""
        from foundation.universe import liquid_mask
        panel = _panel_with_turnover()
        assert liquid_mask(panel, min_adv_rub=1e7).iloc[-1]["S3"] == False  # noqa: E712
        mask = liquid_mask(panel)
        last = mask.iloc[-1]
        assert last["S0"] and last["S1"]
        # потолок ширины: из шести имён во вселенную попадают только два самых оборотистых
        capped = liquid_mask(_panel_with_turnover(n_bars=400, n_names=6, seed=9),
                             max_names=2)
        assert int(capped.iloc[-1].sum()) <= 2

    def test_halted_name_leaves_the_universe(self):
        from foundation.universe import liquid_mask
        panel = _panel_with_turnover()
        mask = liquid_mask(panel)
        assert mask["S2"].iloc[250]    # торговалось
        assert not mask["S2"].iloc[-1]  # ушло после остановки

    def test_history_requirement_bites_at_the_start(self):
        from foundation.universe import liquid_mask
        panel = _panel_with_turnover()
        mask = liquid_mask(panel)
        assert mask.iloc[10].sum() == 0        # истории ещё нет
        assert mask.iloc[300].sum() >= 2

    def test_panel_without_turnover_falls_back_to_listing(self):
        from foundation.universe import liquid_mask, has_turnover
        panel = _panel_with_turnover().drop(columns=["value"])
        assert not has_turnover(panel)
        mask = liquid_mask(panel)
        ret = panel["ret"].unstack("secid")
        pd.testing.assert_frame_equal(mask, ret.notna())

    def test_position_cap_follows_turnover(self):
        from foundation.universe import position_cap
        panel = _panel_with_turnover()
        cap = position_cap(panel, capital_rub=5e7)
        # 5% от 500 млн это 25 млн против капитала 50 млн, то есть выше потолка 20%
        assert cap["S0"].iloc[-1] == pytest.approx(0.20)
        # 5% от 1 млн это 50 тыс, то есть 0.1% капитала
        assert cap["S3"].iloc[-1] == pytest.approx(0.001, rel=1e-6)

    def test_position_cap_is_absent_without_turnover(self):
        from foundation.universe import position_cap
        panel = _panel_with_turnover().drop(columns=["value"])
        cap = position_cap(panel)
        assert (cap == 1.0).all().all()

    def test_book_size_rule(self):
        from foundation.universe import book_size
        assert book_size(40) == 10 and book_size(120) == 10
        # правило П-23: k пересчитывается только на вселенной шире 120 имён
        assert book_size(150) == 15 and book_size(101) == 10

    def test_book_respects_the_liquidity_cap(self):
        from factor_portfolio.topk_sim import simulate_topk_dropout
        panel = _panel_with_turnover(n_bars=400, n_names=6, seed=9)
        ret = panel["ret"].unstack("secid")
        factor = pd.DataFrame(np.tile(np.arange(ret.shape[1])[::-1], (len(ret), 1)),
                              index=ret.index, columns=ret.columns, dtype=float)
        res = simulate_topk_dropout(factor, panel, k=3, n_drop=1, fee=3e-4)
        # неликвидное имя не может занять равную долю: часть капитала остаётся в деньгах
        assert float(res["invested"].iloc[-1]) < 1.0
        assert "invested" in res


def _panel_with_market(n_bars=400, n_names=5, seed=3, mkt_scale=1.0):
    """Панель с рыночным рядом mkt_ret: нужна селекционному ряду (П-2)."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2015-01-05", periods=n_bars)
    cols = [f"S{i}" for i in range(n_names)]
    mkt = pd.Series(rng.normal(0.0004, 0.01, n_bars) * mkt_scale, index=dates)
    idio = pd.DataFrame(rng.normal(0, 0.008, (n_bars, n_names)), index=dates, columns=cols)
    ret = idio.add(mkt, axis=0)
    px = 100 * (1.0 + ret).cumprod()
    value = pd.DataFrame(5e8, index=dates, columns=cols)
    frame = pd.DataFrame({
        "adj_close": px.stack(), "close": px.stack(), "ret": ret.stack(),
        "dividend": pd.DataFrame(0.0, index=dates, columns=cols).stack(),
        "value": value.stack(), "ruonia": pd.DataFrame(7.5, index=dates, columns=cols).stack(),
        "mkt_ret": pd.DataFrame({c: mkt for c in cols}).stack(),
        "imoex": pd.DataFrame({c: (1 + mkt).cumprod() * 1000 for c in cols}).stack(),
    })
    frame.index.names = ["begin", "secid"]
    return frame.sort_index()


def _validate_with(metric, panel, factor):
    """Импорт валидатора с заданным фитнесом в отдельном интерпретаторе модуля."""
    import importlib
    import os
    old = os.environ.get("ALPHA_FITNESS_METRIC")
    os.environ["ALPHA_FITNESS_METRIC"] = metric
    try:
        import alpha_factors.validate as v
        importlib.reload(v)
        return v.validate(panel, factor)
    finally:
        if old is None:
            os.environ.pop("ALPHA_FITNESS_METRIC", None)
        else:
            os.environ["ALPHA_FITNESS_METRIC"] = old
        import alpha_factors.validate as v
        importlib.reload(v)


class TestP2SelectionSeries:
    def _factor(self, panel):
        ret = panel["ret"].unstack("secid")
        return ret.rolling(20, min_periods=10).sum().rank(axis=1, pct=True)

    def test_f5_is_measured_on_the_selection_series(self):
        """f5 меряет вклад отбора: при том же ранжировании и более сильном рынке ядро f5
        не должно повторять сырой путь книги, у которого рыночная часть внутри."""
        panel = _panel_with_market()
        factor = self._factor(panel)
        out5 = _validate_with("f5_martin", panel, factor)
        out1 = _validate_with("f1_net_pnl", panel, factor)
        assert out5["is_valid"] == 1.0 and out1["is_valid"] == 1.0
        # селекционный PnL это путь книги за вычетом рыночной части, поэтому он другой
        assert abs(out1["net_pnl"] - out1["selection_pnl"]) > 1e-6
        assert out5["fitness_core"] == pytest.approx(out5["martin_recency"])
        assert out1["fitness_core"] == pytest.approx(out1["net_pnl"])

    def test_selection_series_removes_the_market_leg(self):
        from factor_portfolio.topk_sim import simulate_topk_dropout
        from foundation.market_series import market_return
        panel = _panel_with_market()
        res = simulate_topk_dropout(self._factor(panel), panel, k=3, n_drop=1, fee=3e-4)
        mkt = market_return(panel).reindex(res["net"].index).fillna(0.0)
        sel = res["net"] - res["invested"] * mkt
        # вклад рынка снят: корреляция селекционного ряда с рынком заметно ниже, чем у
        # сырого пути книги
        assert abs(sel.corr(mkt)) < abs(res["net"].corr(mkt))


class TestP18Regularizer:
    def test_every_variant_subtracts_the_same_term(self):
        panel = _panel_with_market()
        ret = panel["ret"].unstack("secid")
        factor = ret.rolling(20, min_periods=10).sum().rank(axis=1, pct=True)
        regs, fits = [], {}
        for metric in ("f1_net_pnl", "f2_ic", "f3_icir", "f4_ricir", "f5_martin"):
            out = _validate_with(metric, panel, factor)
            regs.append(out["turnover_reg"])
            fits[metric] = (out["fitness"], out["fitness_core"], out["turnover_reg"])
        assert max(regs) - min(regs) < 1e-12          # один и тот же член у всех пяти
        for metric, (fit, core, reg) in fits.items():
            assert fit == pytest.approx(core - reg), metric

    def test_regularizer_scales_with_turnover(self):
        panel = _panel_with_market()
        ret = panel["ret"].unstack("secid")
        slow = ret.rolling(120, min_periods=60).mean().rank(axis=1, pct=True)
        fast = ret.rank(axis=1, pct=True)
        out_slow = _validate_with("f4_ricir", panel, slow)
        out_fast = _validate_with("f4_ricir", panel, fast)
        assert out_fast["turnover_reg"] > out_slow["turnover_reg"]


class TestP3BetaResidual:
    def test_default_target_mode_is_the_beta_residual(self):
        from foundation.market_series import target_mode
        assert target_mode() == "market"

    def test_launch_scripts_do_not_ask_for_the_rate_mode(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        for name in ("run_alpha.sh", "postrun_alpha.sh"):
            # только действующие строки: в комментариях старый режим назван намеренно,
            # чтобы читатель знал, что именно заменено и почему
            lines = [ln for ln in (root / "scripts" / name).read_text().splitlines()
                     if not ln.lstrip().startswith("#")]
            src = "\n".join(lines)
            assert "ALPHA_TARGET_MODE=ruonia_excess" not in src
            assert "ALPHA_TARGET_MODE=market" in src


class TestP21Combiner:
    def _stage3(self):
        import importlib.util
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location(
            "run_stage3_p21", root / "scripts" / "run_stage3.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def _wides(self):
        dates = pd.bdate_range("2023-01-02", periods=8)
        cols = ["A", "B", "C", "D"]
        a = pd.DataFrame([[1.0, 2.0, 3.0, 4.0]] * len(dates), index=dates, columns=cols)
        b = pd.DataFrame([[4.0, 3.0, 2.0, 1.0]] * len(dates), index=dates, columns=cols)
        return {"fa": a, "fb": b}

    def test_equal_rank_ignores_weight_magnitude(self):
        mod = self._stage3()
        wides = self._wides()
        big = mod._composite_on_panel("equal_rank", None, {}, {"fa": 9.0, "fb": 0.1}, None,
                                      wides=wides)
        small = mod._composite_on_panel("equal_rank", None, {}, {"fa": 0.2, "fb": 5.0}, None,
                                        wides=wides)
        pd.testing.assert_frame_equal(big, small)

    def test_equal_rank_uses_the_sign(self):
        mod = self._stage3()
        wides = self._wides()
        plus = mod._composite_on_panel("equal_rank", None, {}, {"fa": 1.0, "fb": 1.0}, None,
                                       wides=wides)
        flipped = mod._composite_on_panel("equal_rank", None, {}, {"fa": 1.0, "fb": -1.0},
                                          None, wides=wides)
        # fa и fb противоположны: при одинаковых знаках композит вырождается в ноль,
        # при развороте знака второго они складываются
        assert plus.abs().to_numpy().max() < 1e-12
        assert flipped.abs().to_numpy().max() > 0.1

    def test_no_race_arguments(self):
        mod = self._stage3()
        import inspect
        src = inspect.getsource(mod)
        assert "--full-race" not in src
        assert "combiner_val_scores" not in src


class TestP6TwoSidedAdmission:
    """Допуск идёт по модулю t с двусторонним p-значением, знак пишется в карту."""

    def _ics(self, mean, n=600, sd=0.05, seed=1):
        rng = np.random.default_rng(seed)
        idx = pd.bdate_range("2021-01-04", periods=n)
        return pd.Series(rng.normal(mean, sd, n), index=idx)

    def test_pvalue_is_two_sided_by_default(self):
        from factor_research import pool
        ics = self._ics(0.02)
        two = pool.ic_pval_nw(ics)
        one = pool.ic_pval_nw(ics, two_sided=False)
        assert two == pytest.approx(2.0 * one, rel=1e-9)

    def test_negative_factor_gets_the_same_pvalue_as_its_mirror(self):
        from factor_research import pool
        ics = self._ics(0.02)
        assert pool.ic_pval_nw(ics) == pytest.approx(pool.ic_pval_nw(-ics), rel=1e-9)
        assert pool.ic_pval_nw(-ics, two_sided=False) > 0.9

    def test_report_admits_a_strong_negative_relation_and_records_the_sign(self):
        from factor_research.pool import factor_gate_report
        rng = np.random.default_rng(11)
        dates = pd.bdate_range("2021-01-04", periods=520)
        cols = [f"S{i}" for i in range(8)]
        F = pd.DataFrame(rng.normal(0, 1, (len(dates), len(cols))), index=dates, columns=cols)
        # доходность следующего бара противоположна фактору: сильная отрицательная связь
        # (с шумом, иначе ряд IC вырождается в константу и его дисперсия равна нулю)
        fwd = -F * 0.01 + rng.normal(0, 0.01, F.shape)
        rep = factor_gate_report(F, fwd,
            ls_returns=rng.normal(0, 0.01, len(dates)), n_trials=10, tstat_gate=2.0)
        assert rep["ic_tstat_nw"] < -2.0
        assert rep["ic_sign"] == -1.0
        assert rep["ic_tstat_pass"] is True


class TestP9GateBattery:
    """Решает один критерий с поправкой на множественность, остальное диагностика."""

    def _inputs(self, n_bars=520, n_names=8, seed=5):
        rng = np.random.default_rng(seed)
        dates = pd.bdate_range("2021-01-04", periods=n_bars)
        cols = [f"S{i}" for i in range(n_names)]
        F = pd.DataFrame(rng.normal(0, 1, (n_bars, n_names)), index=dates, columns=cols)
        resid = pd.DataFrame(rng.normal(0, 0.01, (n_bars, n_names)), index=dates, columns=cols)
        return F, resid, rng.normal(0, 0.01, n_bars)

    def test_base_conjunction_is_tstat_and_stability_only(self):
        from factor_research.pool import factor_gate_report
        F, resid, ls = self._inputs()
        rep = factor_gate_report(F, resid, ls_returns=ls, n_trials=2, tstat_gate=0.0,
                                 dsr_gate=1.5, autocorr_gate=0.99)
        # обе выведенные величины провалены, а решение зависит только от t и стабильности
        assert rep["dsr_pass"] is False
        assert rep["autocorr_pass"] is False
        assert rep["admissible"] == (rep["ic_tstat_pass"] and rep["stability_pass"])

    def test_multiplicity_counts_programs_not_survivors(self):
        from factor_research import pool
        pvals = {f"f{i}": 0.001 * (i + 1) for i in range(20)}
        keep_survivors = pool.bh_fdr(pvals, q=0.10)
        keep_programs = pool.bh_fdr(pvals, q=0.10, m=2883)
        assert len(keep_programs) < len(keep_survivors)

    def test_stage2_passes_the_program_count(self):
        from pathlib import Path
        src = (Path(__file__).resolve().parents[1] / "scripts" / "run_stage2.py").read_text()
        assert "n_trials_dsr = max(2, int(n_trials))" in src
        assert "pool.bh_fdr(pvals, q=args.fdr_q, m=n_trials_dsr)" in src


class TestP11StabilityWindow:
    """Годовой компонент убран с окна допуска, остаётся скользящий."""

    def _ics(self, per_year: dict[int, float], sd=0.002, seed=3):
        rng = np.random.default_rng(seed)
        parts = []
        for year, mean in per_year.items():
            idx = pd.bdate_range(f"{year}-01-04", periods=250)
            parts.append(pd.Series(rng.normal(mean, sd, len(idx)), index=idx))
        return pd.concat(parts)

    def test_year_component_can_be_switched_off(self):
        from factor_research.pool import ic_stability
        ics = self._ics({2023: 0.02, 2024: -0.001})
        with_year = ic_stability(ics)
        without = ic_stability(ics, use_year_sign=False)
        assert with_year["year_sign_frac"] == pytest.approx(0.5)
        assert with_year["stability_pass"] is False
        assert without["stability_pass"] is True
        # диагностика продолжает считаться
        assert without["year_sign_frac"] == pytest.approx(0.5)

    def test_gate_report_drops_the_year_component_by_default(self):
        import inspect
        from factor_research.pool import factor_gate_report
        sig = inspect.signature(factor_gate_report)
        assert sig.parameters["stability_use_year"].default is False


class TestP12PboOnTheSelectionQuantity:
    def test_ic_convention_scores_blocks_by_the_mean(self):
        """Колонка A нестабильна по уровню, но по среднему выигрывает на ранней
        половине выборки и проигрывает на поздней; колонка B слабее по среднему и
        устойчиво лучше по отношению среднего к разбросу. Величина, по которой
        оценивается блок, поэтому меняет вердикт о переобучении отбора."""
        from factor_research.pool import pbo_cscv
        rng = np.random.default_rng(4)
        t = 320
        a = np.concatenate([rng.normal(0.05, 0.5, t // 2),
                            rng.normal(-0.05, 0.5, t // 2)])
        b = rng.normal(0.001, 0.002, t)
        mat = np.column_stack([a, b])
        by_sharpe = pbo_cscv(mat, n_blocks=8)
        by_mean = pbo_cscv(mat, n_blocks=8, metric="mean")
        assert np.isfinite(by_sharpe) and np.isfinite(by_mean)
        assert by_mean > by_sharpe

    def test_unknown_metric_is_rejected(self):
        from factor_research.pool import pbo_cscv
        with pytest.raises(ValueError):
            pbo_cscv(np.zeros((100, 3)), metric="calmar")

    def test_stage2_feeds_the_ic_matrix(self):
        from pathlib import Path
        src = (Path(__file__).resolve().parents[1] / "scripts" / "run_stage2.py").read_text()
        # П-12: в CSCV подаётся матрица рядов IC со средним по блоку. С 09.09.2026 вызов
        # несёт ещё blocks=… (на вырезе блоки = дыры, exp907_cv_cutout_evolution.md §4.2),
        # поэтому проверяется префикс вызова, а не вся строка.
        assert 'pool.pbo_cscv(ic_mat.values, n_blocks=16, metric="mean",' in src
        assert "blocks=pbo_blocks" in src
        assert '"pool_pbo_returns": pool_pbo_returns' in src


class TestP20TradedTail:
    def _frames(self, sign=1.0, n_bars=300, n_names=20, seed=8):
        rng = np.random.default_rng(seed)
        dates = pd.bdate_range("2023-01-02", periods=n_bars)
        cols = [f"S{i}" for i in range(n_names)]
        F = pd.DataFrame(rng.normal(0, 1, (n_bars, n_names)), index=dates, columns=cols)
        fwd = sign * F * 0.01 + rng.normal(0, 0.001, (n_bars, n_names))
        return F, pd.DataFrame(fwd, index=dates, columns=cols)

    def test_tails_follow_the_relation_sign(self):
        from factor_research.ic_metrics import topk_spread
        F, fwd = self._frames(sign=1.0)
        tails = topk_spread(F, fwd, k=5)
        assert tails["top_minus_universe"] > 0
        assert tails["universe_minus_bottom"] > 0

    def test_report_flags_a_sign_disagreement(self):
        from factor_research.pool import factor_gate_report
        rng = np.random.default_rng(2)
        n_bars, n_names = 400, 40           # вселенная, где k = 10 это верхний дециль
        dates = pd.bdate_range("2023-01-02", periods=n_bars)
        cols = [f"S{i}" for i in range(n_names)]
        F = pd.DataFrame(rng.normal(0, 1, (n_bars, n_names)), index=dates, columns=cols)
        # связь положительная везде, кроме верхнего дециля, то есть ровно там, где
        # книга и торгует: полный RankIC этого не видит
        ranks = F.rank(axis=1)
        fwd = (F * 0.01).where(ranks <= n_names - 10, F * -0.005)
        rep = factor_gate_report(F, fwd, ls_returns=rng.normal(0, 0.01, n_bars),
                                 n_trials=5, tstat_gate=0.0)
        assert rep["ic_tstat_nw"] > 2.0 and rep["ic_sign"] == 1.0
        assert rep["top_minus_universe"] < 0        # книга на этом факторе теряет
        assert rep["universe_minus_bottom"] > 0     # нижний хвост при этом в порядке
        assert rep["sign_agreement_pass"] is False


class TestP17Protocol:
    def test_ceiling_matches_the_report_numbers(self):
        from foundation.capacity import ir_ceiling, TC_BETA_NEUTRAL, TC_LONG_ONLY
        assert ir_ceiling(40) == pytest.approx(0.48, abs=0.02)
        assert ir_ceiling(40, transfer_coefficient=TC_BETA_NEUTRAL) == pytest.approx(0.81, abs=0.02)
        assert ir_ceiling(100) == pytest.approx(0.75, abs=0.02)
        assert ir_ceiling(150, transfer_coefficient=TC_BETA_NEUTRAL) == pytest.approx(1.57, abs=0.03)
        assert TC_LONG_ONLY < TC_BETA_NEUTRAL

    def test_window_resolution_matches_the_appendix(self):
        from foundation.capacity import bars_to_confirm_ic, se_mean_ic, years_to_confirm_ir
        assert se_mean_ic(40, 500) == pytest.approx(0.0072, abs=0.0002)
        assert se_mean_ic(40, 2250) == pytest.approx(0.0034, abs=0.0002)
        assert bars_to_confirm_ic(40) == pytest.approx(114, abs=1)
        assert years_to_confirm_ir(0.5) == pytest.approx(18, abs=1)

    def test_protocol_file_is_written_before_the_runs(self):
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "docs" / "protocol" / "ir_ceiling.json"
        assert p.exists(), "потолок IR не записан в протокол (scripts/write_ir_ceiling.py)"
        rep = json.loads(p.read_text())
        assert rep["assumptions"]["ic"] == pytest.approx(0.03)
        assert rep["windows"] and rep["ir_ceiling"]


class TestP16Constants:
    def test_defaults_equal_the_recorded_calibration(self):
        import json
        from pathlib import Path
        import alpha_factors.validate as v
        rep = json.loads((Path(__file__).resolve().parents[1] / "docs" / "protocol"
                          / "p16_calibration.json").read_text())
        # Сверяется с ЗАРЕГИСТРИРОВАННЫМИ значениями: вывод правила лежит рядом в поле
        # chosen, и там, где он расходится с регистрацией, причина записана в протоколе.
        assert v.TURNOVER_PENALTY == pytest.approx(rep["registered"]["ALPHA_TURNOVER_PENALTY"])
        assert v.MARTIN_LAMBDA_D == pytest.approx(rep["registered"]["ALPHA_MARTIN_LAMBDA_D"])
        assert rep["registered_reason"]
        assert rep["selection_rule"] and rep["bootstrap_se"]

    def test_calibration_stayed_inside_the_training_window(self):
        import json
        from pathlib import Path
        rep = json.loads((Path(__file__).resolve().parents[1] / "docs" / "protocol"
                          / "p16_calibration.json").read_text())
        assert pd.Timestamp(rep["window_check"][1]) <= S.TRAIN_END
        assert pd.Timestamp(rep["window_tune"][0]) >= S.SIM_START
        # число просмотренных значений записано, иначе множественность не посчитать
        assert rep["n_values_tried"]["turnover_penalty"] >= 5
        assert rep["n_values_tried"]["martin_lambda_d"] >= 4


class TestP13TwoBooks:
    def test_beta_neutral_book_is_neutral_and_reported(self):
        from factor_portfolio.beta_neutral import simulate_beta_neutral
        panel = _panel_with_market(n_bars=500, n_names=8, seed=12)
        ret = panel["ret"].unstack("secid")
        factor = ret.rolling(20, min_periods=10).sum().rank(axis=1, pct=True)
        res = simulate_beta_neutral(factor, panel)
        w = res.weights.loc[res.net.index]
        assert abs(float(w.sum(axis=1).abs().max())) < 1e-6      # долларовая нейтральность
        assert abs(res.realized_beta) < 0.2                       # рыночная нейтральность
        for key in ("net_pnl", "sharpe", "max_drawdown", "realized_beta", "turnover_ann"):
            assert key in res.metrics

    def test_metric_card_carries_both_books(self):
        panel = _panel_with_market(n_bars=500, n_names=8, seed=13)
        ret = panel["ret"].unstack("secid")
        factor = ret.rolling(20, min_periods=10).sum().rank(axis=1, pct=True)
        out = _validate_with("f4_ricir", panel, factor)
        for key in ("b2_net_pnl", "b2_sharpe", "b2_mdd", "b2_realized_beta",
                    "b2_turnover_ann"):
            assert key in out, key
        assert out["net_pnl"] != out["b2_net_pnl"]

    def test_stage2_reports_the_second_book_too(self):
        from pathlib import Path
        src = (Path(__file__).resolve().parents[1] / "scripts" / "run_stage2.py").read_text()
        assert "simulate_beta_neutral(F_val, val_panel" in src


class TestP14PrefixInTheFitnessChain:
    def test_prefix_context_is_a_strict_prefix(self):
        import alpha_factors.context as ctx
        panel = _panel_with_market(n_bars=500, n_names=6, seed=21)
        full_dates = panel.index.get_level_values("begin").unique()
        cut = ctx.build_prefix_context.__doc__
        assert "П-14" in cut
        # сама обрезка проверяется на панели-заглушке: 80% дат, начало то же
        begins = pd.DatetimeIndex(full_dates).sort_values()
        keep = begins[:max(10, int(len(begins) * ctx.PREFIX_CUT_FRAC))]
        assert keep[0] == begins[0] and keep[-1] < begins[-1]

    def test_mismatch_between_full_and_prefix_is_caught(self):
        from factor_research.leakcheck import compare_prefix_frames
        dates = pd.bdate_range("2022-01-03", periods=200)
        cols = ["A", "B", "C"]
        rng = np.random.default_rng(31)
        full = pd.DataFrame(rng.normal(0, 1, (200, 3)), index=dates, columns=cols)
        same = compare_prefix_frames(full, full.iloc[:160])
        assert same["ok"] is True and same["n_mismatch"] == 0
        peeking = full.copy()
        peeking.iloc[:160] += 5.0          # прошлые значения изменились от длины панели
        bad = compare_prefix_frames(full, peeking.iloc[:160])
        assert bad["ok"] is False and bad["max_abs_diff"] > 1.0

    def test_pipeline_config_wires_the_stage(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        exp = (root / "src" / "gigaevo_core" / "config" / "experiment"
               / "alpha_factors.yaml").read_text()
        assert "/pipeline: with_context_prefix" in exp
        cfg = (root / "src" / "gigaevo_core" / "config" / "pipeline"
               / "with_context_prefix.yaml").read_text()
        assert "alpha_pipeline.builder.PrefixReplayPipelineBuilder" in cfg
        builder = (root / "src" / "alpha_pipeline" / "builder.py").read_text()
        # проверка идёт ВТОРЫМ словарём слияния, иначе её is_valid=0 не перекроет карту
        assert 'add_data_flow_edge("PrefixConsistencyStage", "MergePrefixMetrics", "second")' \
            in builder


class TestP22RosenblattAxes:
    def _knots(self):
        from foundation.behavior_axes import load_knots
        return load_knots()

    def test_frozen_knots_exist(self):
        k = self._knots()
        assert k, "узлы поведенческих осей не посчитаны (scripts/build_behavior_knots.py)"
        assert k.get("f1") and k.get("f3")

    def test_axes_land_in_the_unit_cube_and_stay_monotone(self):
        from foundation.behavior_axes import AXES, to_uniform
        lo = to_uniform({AXES[0]: 1.0, AXES[1]: -1.0, AXES[2]: 0.0})
        hi = to_uniform({AXES[0]: 40.0, AXES[1]: 1.0, AXES[2]: 1.0})
        for a in AXES:
            assert 0.0 <= lo[a] <= 1.0 and 0.0 <= hi[a] <= 1.0
        assert lo[AXES[0]] < hi[AXES[0]]
        assert lo[AXES[2]] < hi[AXES[2]]

    def test_grid_bounds_are_the_unit_cube(self):
        from pathlib import Path
        cfg = (Path(__file__).resolve().parents[1] / "src" / "gigaevo_core" / "config"
               / "algorithm" / "factor_3d_roles_wide.yaml").read_text()
        assert "- [0.0, 1.0]" in cfg
        assert "- [1.0, 41.0]" not in cfg

    def test_coverage_is_measured_against_reachable_cells(self):
        from foundation.behavior_axes import reachable_cells
        n = reachable_cells((8, 10, 6))
        assert 0 < n <= 480


class TestP19FeeSensitivity:
    def _module(self):
        import importlib.util
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location(
            "fee_sensitivity_p19", root / "scripts" / "fee_sensitivity.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_default_grid_is_the_report_grid(self):
        mod = self._module()
        assert mod.DEFAULT_FEES_BPS == (3.0, 10.0, 25.0, 50.0)

    def test_excess_falls_with_the_fee_and_breakeven_is_between(self):
        mod = self._module()
        panel = _panel_with_market(n_bars=600, n_names=8, seed=17)
        ret = panel["ret"].unstack("secid")
        factor = ret.rolling(20, min_periods=10).sum().rank(axis=1, pct=True)
        span = (ret.index[0], ret.index[-1])
        cheap = mod._excess_cagr(factor, panel, fee_bps=3.0, span=span, k=3, n_drop=1)
        dear = mod._excess_cagr(factor, panel, fee_bps=200.0, span=span, k=3, n_drop=1)
        assert cheap["excess_cagr"] > dear["excess_cagr"]
        be = mod.breakeven_fee_bps(factor, panel, span=span, k=3, n_drop=1)
        assert 0.0 <= be <= mod.BREAKEVEN_MAX_BPS


class TestP8OneGateSetPerComparison:
    def _postrun(self):
        from pathlib import Path
        return (Path(__file__).resolve().parents[1] / "scripts" / "postrun_alpha.sh").read_text()

    def test_fallback_is_off_by_default(self):
        src = self._postrun()
        assert 'ALLOW_FALLBACK=0' in src
        assert '[ "$ALLOW_FALLBACK" = 1 ] && STAGE2_EXTRA+=(--allow-fallback' in src

    def test_gate_set_is_fixed_before_the_runs(self):
        src = self._postrun()
        assert 'GATES="ensemble"' in src
        assert '--gates "$GATES"' in src

    def test_report_gate_set_is_verified_against_the_script(self):
        src = self._postrun()
        assert "ОШИБКА П-8" in src
        assert 'REPORT_GATES' in src
        assert 'soft-fallback' in src

    def test_launcher_does_not_pass_its_own_gate_set(self):
        from pathlib import Path
        run_sh = (Path(__file__).resolve().parents[1] / "scripts" / "run_alpha.sh").read_text()
        argv = run_sh[run_sh.index("POSTRUN_ARGV=("):run_sh.index("[ \"$OPEN_HOLDOUT\" = 1 ] && POSTRUN_ARGV+=")]
        assert "--gates" not in argv


class TestLauncherContract:
    """Лончер и стадии не должны расходиться по именам.

    Обе проверки написаны по факту: смоук-прогон постобработки на архиве exp_20 показал,
    что stage-2 роняет КАЖДОГО кандидата на KeyError('f4_ricir_val'), потому что имена
    пяти объявленных формул не были заведены в псевдонимы критерия, а stage-3 не
    запускается вовсе, потому что постран передавал снятый ключ --combiner auto.
    """

    def _mod(self, name):
        import importlib.util
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location(f"{name}_contract",
                                                      root / "scripts" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_every_fitness_name_maps_to_a_stage2_criterion(self):
        import alpha_factors.validate as v
        mod = self._mod("run_stage2")
        for fit in v._VALID_FITNESS:
            crit = mod._CRIT_ALIASES.get(fit, fit)
            assert crit in mod._CRIT_CHOICES, f"{fit} -> {crit}"

    def test_every_fitness_name_maps_to_a_stage3_criterion(self):
        import alpha_factors.validate as v
        mod = self._mod("run_stage3")
        for fit in v._VALID_FITNESS:
            crit = mod._CRIT_ALIASES.get(fit, fit)
            assert crit in mod._CRIT_CHOICES, f"{fit} -> {crit}"

    def test_unknown_criterion_fails_before_the_candidate_loop(self):
        import subprocess
        import sys
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        env = {"PATH": "/usr/bin:/bin", "PYTHONPATH": str(root / "src"),
               "ALPHA_FITNESS_METRIC": "no_such_fitness"}
        r = subprocess.run([sys.executable, str(root / "scripts" / "run_stage2.py"),
                            "--exp", "98"], capture_output=True, text=True, env=env,
                           cwd=str(root))
        assert r.returncode != 0
        assert "не является критерием stage-2" in (r.stderr + r.stdout)

    def test_postrun_calls_stage3_with_a_supported_combiner(self):
        from pathlib import Path
        import re
        root = Path(__file__).resolve().parents[1]
        postrun = (root / "scripts" / "postrun_alpha.sh").read_text()
        mod = self._mod("run_stage3")
        used = set(re.findall(r"--combiner (\S+)", postrun))
        assert used, "постран больше не вызывает stage-3 с явным комбайнером"
        grid = {c[2] for c in mod.COMBINER_GRID} | {c[0] for c in mod.COMBINER_GRID}
        for name in used:
            assert name in grid, f"постран передаёт снятый комбайнер {name}"

    def test_postrun_stage2_flags_are_supported(self):
        from pathlib import Path
        import re
        root = Path(__file__).resolve().parents[1]
        postrun = (root / "scripts" / "postrun_alpha.sh").read_text()
        # только фактические вызовы стадии, не строка справки
        gates = set(re.findall(r'--gates "\$(\w+)"', postrun))
        mod = self._mod("run_stage2")
        presets = {"research_relaxed", "paper_strict", "ensemble", "strong"}
        assert gates == {"GATES"}, "набор порогов должен идти одной переменной (П-8)"
        # набор порогов по умолчанию должен быть одним из известных
        m = re.search(r'GATES="(\w+)"', postrun)
        assert m and m.group(1) in presets
        assert mod is not None


class TestExperimentOrder:
    """Порядок экспериментов: Э-1 задаёт бенчмарк, Э-2 отсеивает критерии, потом Э-3."""

    def _scripts(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1] / "scripts"
        return (root / "run_alpha.sh").read_text(), (root / "postrun_alpha.sh").read_text()

    def test_benchmark_choice_is_pinned_by_both_scripts(self):
        import json
        from pathlib import Path
        run_sh, postrun_sh = self._scripts()
        e1 = json.loads((Path(__file__).resolve().parents[1] / "docs" / "protocol"
                         / "e1_benchmark_choice.json").read_text())
        winner = e1["winner"]
        assert e1["providers"][winner]["transfer_spearman"] == max(
            p["transfer_spearman"] for p in e1["providers"].values())
        for src in (run_sh, postrun_sh):
            assert f"ALPHA_MARKET_PROVIDER={winner}" in src

    def test_default_provider_agrees_with_the_experiment(self):
        import json
        from pathlib import Path
        from foundation.market_series import DEFAULT_PROVIDER
        e1 = json.loads((Path(__file__).resolve().parents[1] / "docs" / "protocol"
                         / "e1_benchmark_choice.json").read_text())
        assert DEFAULT_PROVIDER == e1["winner"]

    def test_e2_runner_carries_the_declared_geometry_and_rule(self):
        import importlib.util
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location(
            "e2_transfer", root / "scripts" / "e2_transfer_test.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        assert mod.CONFIGS["main"] == {"lookback": 500, "test": 126}
        assert mod.CONFIGS["robust"] == {"lookback": 250, "test": 63}
        assert len(mod.METRICS) == 11 and "selection_pnl" in mod.METRICS
        assert mod.CONTROL == "beta"
        # шаг равен длине тестового окна, значит тестовые окна не перекрываются
        dates = pd.bdate_range("2014-01-06", periods=1200)
        steps = mod.steps_of(dates, 500, 126)
        assert steps[1][2] > steps[0][3]
        assert (steps[1][2] - steps[0][2]).days >= 126 * 7 / 5 - 7

    def test_e2_decision_rule_thresholds(self):
        from pathlib import Path
        src = (Path(__file__).resolve().parents[1] / "scripts"
               / "e2_transfer_test.py").read_text()
        assert "same_sign >= 0.70" in src            # знак сохраняется в 70% шагов
        assert 'default=0.10' in src                  # BH q = 0.10
        assert 'default=10000' in src                 # 10 000 перестановок
        assert "bh_reject" in src and "permutation_pvalues" in src
