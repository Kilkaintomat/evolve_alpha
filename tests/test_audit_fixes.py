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
        from foundation.universe import liquid_mask
        panel = _panel_with_turnover()
        mask = liquid_mask(panel)
        last = mask.iloc[-1]
        assert not last["S3"]          # оборот 1 млн руб против порога 10 млн
        assert last["S0"] and last["S1"]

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
