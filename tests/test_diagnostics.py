"""Unit tests for the honest-LS friction overlays (src/factor_portfolio/ls_frictions.py)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.ls_frictions import (
    BORROW_SPREAD,
    apply_frictions,
    cal_day_frac,
    excess_over_ruonia,
    ruonia_daily,
    short_carry_cost,
    short_div_penalty,
    short_gross,
)


@pytest.fixture()
def synth() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tiny 3-name panel (10 consecutive weekdays) + a constant-weight LS book."""
    dates = pd.bdate_range("2024-01-01", periods=10)
    names = ["AAA", "BBB", "CCC"]
    idx = pd.MultiIndex.from_product([dates, names], names=["begin", "secid"])
    n = len(idx)
    panel = pd.DataFrame({
        "close": np.full(n, 100.0),
        "ret": np.zeros(n),
        "dividend": np.zeros(n),
        "ruonia": np.full(n, 16.0),   # 16% annual — the 2024 regime
    }, index=idx)
    # BBB pays a 10 RUB dividend (10% of price) on the 5th bar
    panel.loc[(dates[4], "BBB"), "dividend"] = 10.0
    weights = pd.DataFrame(0.0, index=dates, columns=names)
    weights["AAA"] = 0.5    # long
    weights["BBB"] = -0.3   # short through the dividend
    weights["CCC"] = -0.2   # short
    return panel, weights


def test_cal_day_frac_weekend_gap(synth):
    _, weights = synth
    frac = cal_day_frac(weights.index)
    assert frac.iloc[0] == 0.0                       # nothing accrues on the first bar
    assert frac.iloc[1] == pytest.approx(1.0 / 365.0)
    # Monday after a weekend carries the 3-calendar-day gap
    mondays = [i for i, d in enumerate(weights.index) if d.dayofweek == 0 and i > 0]
    assert all(frac.iloc[i] == pytest.approx(3.0 / 365.0) for i in mondays)


def test_short_gross(synth):
    _, weights = synth
    g = short_gross(weights)
    assert np.allclose(g.values, 0.5)                # |−0.3| + |−0.2|


def test_carry_is_spread_on_short_gross(synth):
    panel, weights = synth
    carry = short_carry_cost(weights, panel)          # rebate_proceeds=True
    frac = cal_day_frac(weights.index)
    expected = 0.5 * BORROW_SPREAD * frac
    assert np.allclose(carry.values, expected.values)
    # pessimistic bound adds the full RUONIA charge on the short gross
    carry_gross = short_carry_cost(weights, panel, rebate_proceeds=False)
    expected_gross = 0.5 * (BORROW_SPREAD + 0.16) * frac
    assert np.allclose(carry_gross.values, expected_gross.values)
    assert (carry_gross >= carry - 1e-15).all()


def test_carry_zero_without_shorts(synth):
    panel, weights = synth
    long_only = weights.clip(lower=0.0)
    assert short_carry_cost(long_only, panel).abs().sum() == 0.0
    assert short_div_penalty(long_only, panel).abs().sum() == 0.0


def test_short_div_penalty_is_tax_gap(synth):
    panel, weights = synth
    pen = short_div_penalty(weights, panel)
    ex_date = weights.index[4]
    # only BBB pays, short |w|=0.3, div yield 10%, missing piece is 13% of the dividend
    assert pen.loc[ex_date] == pytest.approx(0.3 * 0.10 * 0.13)
    assert pen.drop(ex_date).abs().sum() == 0.0


def test_apply_frictions_composes(synth):
    panel, weights = synth
    net = pd.Series(0.001, index=weights.index)
    honest = apply_frictions(net, weights, panel)
    manual = net - short_carry_cost(weights, panel) - short_div_penalty(weights, panel)
    assert np.allclose(honest.values, manual.values)
    assert (honest <= net + 1e-15).all()


def test_ruonia_daily_and_excess(synth):
    panel, weights = synth
    r = ruonia_daily(panel, weights.index)
    assert r.iloc[1] == pytest.approx(0.16 / 365.0)
    flat = pd.Series(0.16 / 365.0, index=weights.index)
    ex = excess_over_ruonia(flat, panel)
    assert ex.iloc[0] == pytest.approx(0.16 / 365.0)  # first bar accrues nothing
    assert np.allclose(ex.iloc[1:][cal_day_frac(weights.index).iloc[1:] == 1.0 / 365.0], 0.0)
