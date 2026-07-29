"""Скользящая бета: числитель и знаменатель обязаны считаться по одним наблюдениям.

Дефект, который здесь закрывается. Бета считалась как
``y.rolling(w).cov(x) / x.rolling(w).var()``: ковариация берёт бары, где есть И бумага, И
рынок, а дисперсия все бары рынка в окне. У бумаги с пропуском (остановка торгов, первые
бары после размещения, день без сделок) знаменатели расходятся, и оценка смещается на
множитель $(n_x-1)/(n_{xy}-1)$. На окне в десять баров с одним пропуском это 10\\%.

Проверка простая: ряд строится с известной бетой, в бумагу вносится пропуск, оценка обязана
остаться прежней. Затронуты все места, где бета считается: оператор DSL, цель приспособления
(бета-резидуал П-3), книга B2 и остаток регрессии GTJA.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "src" / "alpha_factors"))

TRUE_BETA = 1.5


def _series(n: int = 60, seed: int = 3) -> tuple[pd.DataFrame, pd.Series]:
    idx = pd.date_range("2020-01-01", periods=n, freq="B")
    rng = np.random.default_rng(seed)
    mkt = pd.Series(rng.normal(0.0, 0.012, n), index=idx)
    stock = pd.DataFrame({"A": TRUE_BETA * mkt.to_numpy()}, index=idx)   # ровно бета, без шума
    return stock, mkt


def _with_gap(stock: pd.DataFrame, pos: int = -4) -> pd.DataFrame:
    out = stock.copy()
    out.iloc[pos, 0] = np.nan
    return out


class TestRegbetaOperator:
    def test_exact_beta_without_gaps(self):
        from helper import REGBETA
        stock, mkt = _series()
        assert float(REGBETA(stock, mkt, 20).iloc[-1, 0]) == pytest.approx(TRUE_BETA, abs=1e-9)

    def test_gap_in_the_stock_does_not_move_the_estimate(self):
        from helper import REGBETA
        stock, mkt = _series()
        with_gap = float(REGBETA(_with_gap(stock), mkt, 20).iloc[-1, 0])
        assert with_gap == pytest.approx(TRUE_BETA, abs=1e-9)

    def test_zero_variance_market_gives_nan_not_inf(self):
        from helper import REGBETA
        stock, mkt = _series()
        flat = pd.Series(0.0, index=mkt.index)
        assert not np.isfinite(float(REGBETA(stock, flat, 20).iloc[-1, 0]))


class TestResidualTarget:
    def test_residual_is_zero_when_the_stock_is_pure_beta(self):
        from factor_research.ic_metrics import residualize_returns
        stock, mkt = _series()
        resid = residualize_returns(stock, mkt, window_bars=20)
        assert float(resid.iloc[25:, 0].abs().max()) < 1e-9

    def test_gap_does_not_leak_into_the_residual(self):
        from factor_research.ic_metrics import residualize_returns
        stock, mkt = _series()
        resid = residualize_returns(_with_gap(stock, pos=30), mkt, window_bars=20)
        tail = resid.iloc[35:, 0].dropna()
        assert float(tail.abs().max()) < 1e-9


class TestRegresiOperator:
    def test_residual_of_a_pure_linear_relation_is_zero(self):
        from seed_pools.ops import REGRESI
        stock, mkt = _series()
        x = pd.DataFrame({"A": mkt.to_numpy()}, index=stock.index)
        r = REGRESI(_with_gap(stock), x, 20)
        assert float(r.iloc[25:, 0].dropna().abs().max()) < 1e-9


class TestBetaNeutralBook:
    def test_book_betas_match_the_known_value_with_a_gap(self):
        from factor_portfolio.beta_neutral import shrink_beta
        stock, mkt = _series(n=400)
        two = stock.assign(B=stock["A"].to_numpy())          # сжатие Вашичека требует кросс-секции
        b = shrink_beta(_with_gap(two, pos=300), mkt, window=250, min_periods=125)
        assert float(b.iloc[-1, 0]) == pytest.approx(TRUE_BETA, abs=1e-6)
