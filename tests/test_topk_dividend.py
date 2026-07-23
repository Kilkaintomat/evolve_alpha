"""Regression: topk_sim must count dividends exactly once (fixed 2026-07-23).

``panel["ret"]`` is a TOTAL-return series (build_panel embeds 0.87*div in it),
so the standing book earns the net dividend through the price move. A prior
version ALSO credited 0.87*div/close_prev to cash on the ex-dividend bar, which
double-counted the dividend and inflated CAGR/net_pnl (more for high-yield
names, biasing selection). These tests pin the single-count contract: the
``dividend`` column no longer influences the book, and an explicit hand-computed
path matches.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.topk_sim import simulate_topk_dropout


def _panel(dates, secids, ret, close=100.0, dividend=None, ruonia=0.0):
    idx = pd.MultiIndex.from_product([dates, secids], names=["begin", "secid"])
    df = pd.DataFrame(index=idx)
    df["ret"] = np.asarray(ret, dtype=float).reshape(len(dates) * len(secids))
    df["close"] = close
    df["dividend"] = 0.0 if dividend is None else np.asarray(dividend, dtype=float).reshape(-1)
    df["ruonia"] = ruonia
    return df


def test_dividend_column_does_not_affect_book():
    """ret already embeds the dividend; the dividend column must be inert."""
    dates = pd.date_range("2020-01-01", periods=30, freq="B")
    secids = ["AAA"]
    rng = np.random.default_rng(0)
    ret = rng.normal(0.001, 0.01, size=(30, 1))
    factor = pd.DataFrame(1.0, index=dates, columns=secids)

    # a fat dividend on one held bar: under the old double-count this would add
    # ~8.7% of position value to cash; under the fix it changes nothing.
    div = np.zeros((30, 1))
    div[15, 0] = 10.0  # 10 rub on a 100 close = 10% gross, 8.7% net

    p_no_div = _panel(dates, secids, ret, dividend=None)
    p_with_div = _panel(dates, secids, ret, dividend=div)

    card_no = simulate_topk_dropout(factor, p_no_div, k=10, n_drop=1, fee=0.0)
    card_div = simulate_topk_dropout(factor, p_with_div, k=10, n_drop=1, fee=0.0)

    assert card_no["net_pnl"] == card_div["net_pnl"]
    assert np.allclose(card_no["equity"].to_numpy(), card_div["equity"].to_numpy(),
                       rtol=0.0, atol=0.0)


def test_single_name_total_return_counted_once():
    """Flat raw close, one 8.7% net-dividend bar encoded in ret -> net_pnl 0.087,
    not 0.174 (the double-counted value)."""
    dates = pd.date_range("2020-01-01", periods=6, freq="B")
    secids = ["AAA"]
    # total return: 0 everywhere except the ex-div bar where (100+8.7)/100-1
    ret = np.zeros((6, 1))
    ret[3, 0] = 0.087
    div = np.zeros((6, 1))
    div[3, 0] = 10.0
    factor = pd.DataFrame(1.0, index=dates, columns=secids)

    card = simulate_topk_dropout(factor, _panel(dates, secids, ret, dividend=div),
                                 k=10, n_drop=1, fee=0.0)
    # bought at the close of bar 1 (score = factor.shift(1) is NaN on bar 0),
    # fully invested through the ex-div bar -> one 8.7% gain, counted once.
    assert card["net_pnl"] == pytest.approx(0.087, abs=1e-9)
