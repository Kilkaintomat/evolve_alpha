"""Контур intraday_hour: тайминг, комиссии, дивиденды, книга B2 на часовой сетке.

Конвенция контура: часовая панель кодирует ret как total-return открытие-к-открытию,
поэтому прежняя механика симуляторов (score.shift(1), первый заработанный бар t+2)
означает: сигнал по закрытию часа h -> исполнение по открытию часа h+1 (3 б.п. за
сторону) -> результат по открытию часа h+2. Тесты пришпиливают ровно это.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.beta_neutral import simulate_beta_neutral
from factor_portfolio.topk_sim import simulate_topk_dropout

REPO = Path(__file__).resolve().parents[1]


def _hourly_index(n_days: int, hours=range(10, 19)) -> pd.DatetimeIndex:
    days = pd.bdate_range("2020-01-06", periods=n_days)
    stamps = [d + pd.Timedelta(hours=h) for d in days for h in hours]
    return pd.DatetimeIndex(stamps)


def _panel_from_opens(opens: pd.DataFrame, dividend: pd.DataFrame | None = None) -> pd.DataFrame:
    """Панель контура из матрицы опенов: ret = (open + 0.87*div)/open_prev - 1."""
    div = dividend if dividend is not None else opens * 0.0
    ret = (opens + 0.87 * div) / opens.shift(1) - 1.0
    long = pd.DataFrame({
        "ret": ret.stack(future_stack=True),
        "open": opens.stack(future_stack=True),
        "close": opens.stack(future_stack=True),
        "dividend": div.stack(future_stack=True),
    })
    long["ruonia"] = 0.0
    long.index.names = ["begin", "secid"]
    return long.sort_index()


def test_timing_close_h_signal_open_h1_fill_open_h2_result():
    """Фактор бара h (клоуз часа h) торгуется на баре h+1 (опен) и первый результат
    приходит на баре h+2 равным open(h+2)/open(h+1) - 1."""
    idx = _hourly_index(5)  # 45 часовых баров
    rng = np.random.default_rng(7)
    opens = pd.DataFrame(
        100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.004, size=(len(idx), 2)), axis=0),
        index=idx, columns=["AAA", "BBB"])
    panel = _panel_from_opens(opens)

    h = 20  # бар сигнала
    factor = pd.DataFrame(np.nan, index=idx, columns=["AAA", "BBB"])
    factor.iloc[h:, 0] = 1.0  # с бара h фактор голосует за AAA

    m = simulate_topk_dropout(factor, panel, k=1, n_drop=1, fee=0.0)
    eq = m["equity"]

    # до бара h+1 включительно книга стоит в деньгах: equity == 1
    assert np.allclose(eq.iloc[: h + 2], 1.0)
    # бар h+2: первый заработанный ret = open(h+2)/open(h+1) - 1
    want = opens.iloc[h + 2, 0] / opens.iloc[h + 1, 0]
    assert eq.iloc[h + 2] == pytest.approx(want, rel=1e-12)
    # дальше equity идёт по опенам AAA (куплено по open(h+1))
    want_path = opens.iloc[h + 5, 0] / opens.iloc[h + 1, 0]
    assert eq.iloc[h + 5] == pytest.approx(want_path, rel=1e-12)


def test_fee_3bp_charged_on_entry_and_exit():
    """3 б.п. с notional на входе и 3 б.п. на выходе (обе стороны каждой сделки)."""
    idx = _hourly_index(4)
    opens = pd.DataFrame(100.0, index=idx, columns=["AAA", "BBB"])
    panel = _panel_from_opens(opens)
    fee = 3e-4

    h, m_bar = 10, 25
    factor = pd.DataFrame(np.nan, index=idx, columns=["AAA", "BBB"])
    factor.iloc[h:m_bar, 0] = 1.0     # держим AAA
    factor.iloc[m_bar:, 1] = 1.0      # затем BBB вытесняет AAA (k=1)

    m = simulate_topk_dropout(factor, panel, k=1, n_drop=1, fee=fee)
    invest = 1.0 / (1.0 + fee)                     # покупка AAA: notional с резервом на fee
    fees_entry_aaa = invest * fee
    # продажа AAA по той же цене (opens плоские) и покупка BBB на вырученные деньги
    proceeds = invest * (1.0 - fee)
    invest_bbb = proceeds / (1.0 + fee)
    want_fees = fees_entry_aaa + invest * fee + invest_bbb * fee
    assert m["fees_total"] == pytest.approx(want_fees, rel=1e-9)
    assert m["swaps"] == 1  # счётчик swap считает продажи: одна замена AAA -> BBB


def test_dividend_in_gap_bar_flows_through_total_return():
    """Дивиденд в баре разрыва: держатель получает 0.87*div через ret, книга без
    дивидендной колонки в кэше ничего не получает дополнительно."""
    idx = _hourly_index(4)
    opens = pd.DataFrame(100.0, index=idx, columns=["AAA", "BBB"])
    div = opens * 0.0
    gap_bar = 18  # первый бар третьего дня
    div.iloc[gap_bar, 0] = 10.0
    # экс-дивидендный гэп: цена падает на величину дивиденда
    opens.iloc[gap_bar:, 0] = 90.0
    panel = _panel_from_opens(opens, dividend=div)

    factor = pd.DataFrame(np.nan, index=idx, columns=["AAA", "BBB"])
    factor.iloc[:, 0] = 1.0
    m = simulate_topk_dropout(factor, panel, k=1, n_drop=1, fee=0.0)
    # (90 + 8.7)/100 - 1 = -1.3% на баре разрыва, дальше плоско
    assert m["net_pnl"] == pytest.approx((90.0 + 8.7) / 100.0 - 1.0, rel=1e-12)


def test_builder_dividend_units_and_gap_bar():
    """hourly_dividends: деление на sf_last и постановка на первый бар экс-дня."""
    spec = importlib.util.spec_from_file_location(
        "build_panel_hourly", REPO / "scripts" / "build_panel_hourly.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    days = pd.bdate_range("2024-07-08", periods=5)
    didx = pd.MultiIndex.from_product([days, ["AAA"]], names=["begin", "secid"])
    daily = pd.DataFrame(index=didx)
    daily["dividend"] = [0.0, 0.0, 0.0, 100.0, 0.0]  # экс-день = days[3]
    daily["shares_factor"] = 10.0                     # до-сплитовые рубли: делим на 10

    bars = []
    for d in days:
        for h in (10, 11, 12):
            bars.append({"secid": "AAA", "begin": d + pd.Timedelta(hours=h),
                         "date": d})
    bars = pd.DataFrame(bars)

    out = mod.hourly_dividends(daily, bars)
    assert len(out) == 1
    (ts, secid), value = next(iter(out.items())), None
    ts, secid = out.index[0]
    assert secid == "AAA"
    assert ts == days[3] + pd.Timedelta(hours=10)  # первый бар экс-дня
    assert out.iloc[0] == pytest.approx(10.0)      # 100 / sf_last(10)


def test_b2_top3_drop2_builds_on_hourly_grid():
    """Бета-нейтральная книга top_k=3/n_drop=2 строится на часовой сетке."""
    idx = _hourly_index(40)  # 360 баров: хватает на бету (min 125)
    rng = np.random.default_rng(11)
    names = [f"S{i:02d}" for i in range(12)]
    mkt = pd.Series(rng.normal(0.0, 0.003, len(idx)), index=idx)
    betas = rng.uniform(0.5, 1.5, len(names))
    ret = pd.DataFrame(
        mkt.to_numpy()[:, None] * betas[None, :] + rng.normal(0.0, 0.004, (len(idx), len(names))),
        index=idx, columns=names)
    panel = pd.DataFrame({"ret": ret.stack(future_stack=True)})
    panel["close"] = 100.0
    panel["mkt_ret"] = np.repeat(mkt.to_numpy(), len(names))
    panel["ruonia"] = 0.0
    panel.index.names = ["begin", "secid"]

    factor = ret.rolling(20, min_periods=5).mean()  # произвольный каузальный фактор
    res = simulate_beta_neutral(factor, panel.sort_index(), sim_start=idx[130],
                                top_k=3, n_drop=2)
    assert res.metrics["top_k"] == 3.0
    assert res.metrics["n_drop"] == 2.0
    assert np.isfinite(res.metrics["net_pnl"])
    assert len(res.net) > 0


def test_eval_protocol_env_switch():
    """ALPHA_EVAL_RESAMPLE/ALPHA_EVAL_LAG переключают протокол, числа не меняются."""
    code = (
        "from foundation.eval_protocol import EVAL_PROTOCOL as P; "
        "assert P.resample == '1h', P.resample; "
        "assert P.lag == 'decide_t_trade_t1_open', P.lag; "
        "assert P.exec_lag_bars == 2 and P.ic_skip_bars == 1 and P.boundary_skip_bars == 2; "
        "print('ok')")
    env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin",
           "ALPHA_EVAL_RESAMPLE": "1h", "ALPHA_EVAL_LAG": "decide_t_trade_t1_open"}
    r = subprocess.run([sys.executable, "-c", code], env=env, cwd=REPO,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "ok"


def test_annual_bars_env_switch():
    """ALPHA_ANNUAL_BARS доезжает до аннуализации симуляторов."""
    code = (
        "from foundation.annualization import ANNUAL_BARS; "
        "from factor_portfolio import topk_sim; "
        "assert ANNUAL_BARS == 2458.0, ANNUAL_BARS; "
        "assert topk_sim.ANNUAL_DAYS == 2458.0, topk_sim.ANNUAL_DAYS; "
        "print('ok')")
    env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin", "ALPHA_ANNUAL_BARS": "2458"}
    r = subprocess.run([sys.executable, "-c", code], env=env, cwd=REPO,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "ok"
