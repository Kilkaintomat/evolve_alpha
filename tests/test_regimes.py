"""Разметка режимов и разрез результата по ним (walk-forward по режимам, 2026-09-03)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_research import regimes as rg


def _mkt(n=2000, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n, freq="B")
    return pd.Series(rng.normal(0.0004, 0.012, n), index=idx)


def test_threshold_comes_from_fit_only():
    """Порог напряжения считается по окну обучения и не зависит от окна допуска."""
    m = _mkt()
    fit, val = m.iloc[:1200], m.iloc[1200:]
    t1 = rg.fit_scheme(fit)
    t2 = rg.fit_scheme(fit)
    assert t1 == t2
    # порог по другому окну ДОЛЖЕН отличаться — иначе разметка не про режим, а про шум
    assert rg.fit_scheme(val * 3.0) != t1


def test_labels_cover_only_bars_with_full_features():
    """Первые бары окна не имеют полного окна признаков и остаются без метки."""
    m = _mkt()
    sch = rg.label_bars(m, rg.fit_scheme(m))
    assert sch.labels.iloc[:100].isna().all()
    assert sch.labels.notna().sum() > 0
    assert set(sch.labels.dropna().unique()) <= set(rg.REGIMES)


def test_breakdown_splits_the_same_series():
    """Сумма баров по режимам не превышает длину ряда, разрез не создаёт наблюдений."""
    m = _mkt()
    sch = rg.label_bars(m, rg.fit_scheme(m))
    ics = pd.Series(np.random.default_rng(1).normal(0, 0.05, len(m)), index=m.index)
    bd = rg.regime_breakdown(ics, sch, min_bars=10)
    assert sum(r["bars"] for r in bd.values()) <= len(ics)
    assert set(bd) == set(rg.REGIMES)


def test_thin_regime_is_neither_pass_nor_fail():
    """Режим с горсткой баров помечается тонким и в зачёт не идёт."""
    m = _mkt(n=400)
    sch = rg.label_bars(m, rg.fit_scheme(m))
    ics = pd.Series(0.02, index=m.index)          # знак всюду положительный
    bd = rg.regime_breakdown(ics, sch, min_bars=10_000)   # все режимы заведомо тонкие
    assert all(r["thin"] for r in bd.values())
    assert rg.regimes_passed(bd, 1.0) == 0
    assert rg.regimes_available(bd) == 0


def test_sign_is_respected_not_direction():
    """Фактор с устойчиво ОТРИЦАТЕЛЬНЫМ IC проходит режимы: знак разворачивается ниже."""
    m = _mkt()
    sch = rg.label_bars(m, rg.fit_scheme(m))
    ics = pd.Series(-0.03, index=m.index)
    bd = rg.regime_breakdown(ics, sch, min_bars=10)
    assert rg.regimes_passed(bd, -1.0) == rg.regimes_available(bd)
    assert rg.regimes_passed(bd, +1.0) == 0


def test_book_pnl_is_compounded_within_regime():
    m = _mkt(n=600)
    sch = rg.label_bars(m, rg.fit_scheme(m))
    ics = pd.Series(0.01, index=m.index)
    book = pd.Series(0.001, index=m.index)
    bd = rg.regime_breakdown(ics, sch, book_returns=book, min_bars=5)
    for r in bd.values():
        if r["book_bars"]:
            assert r["book_net_pnl"] == pytest.approx(1.001 ** r["book_bars"] - 1.0, rel=1e-9)
