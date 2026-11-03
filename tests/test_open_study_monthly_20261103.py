from dataclasses import replace
import numpy as np
import pandas as pd
import pytest
from scripts import open_study_f20_monthly_20261103 as monthly
from scripts.open_study_vwap_20261103 import Execution, replay, monthly_trade_mask


def market():
    dates = pd.bdate_range('2024-12-30', '2025-03-10')
    x = pd.DataFrame(100., index=dates, columns=['A', 'B'])
    return {'close': x, 'execution_vwap': x.copy(), 'value': x*1e5, 'med_value': x*1e5,
            'key_rate': pd.Series(20., index=dates), 'div': x*0, 'U': x.notna()}


FREE = Execution(capital=1e6, participation=.01, commission_bps=0, impact_coefficient=0,
                 charge_spread=False, charge_carry=False, monthly_only=True)


def test_monthly_residual_and_exit_wait_until_next_month():
    d = market(); dates = d['close'].index
    targets = np.tile([1., 0.], (len(dates), 1))
    targets[dates >= '2025-02-03'] = 0
    c, _, fills = replay(targets, d, '2025-01-01', '2025-03-10', FREE)
    trades = pd.Series(fills[:, 0], index=c.index)
    assert trades[trades.ne(0)].to_dict() == {
        pd.Timestamp('2025-01-01'): 1000., pd.Timestamp('2025-02-03'): 1000., pd.Timestamp('2025-03-03'): -1000.}
    assert c.names.iloc[-1] == 1  # liquidity cap leaves half the exit pending


def test_midmonth_window_and_missing_quote_do_not_add_trade_days():
    d = market(); targets = np.tile([.5, 0.], (len(d['close']), 1))
    d['execution_vwap'].loc['2025-02-03', 'A'] = np.nan
    c, _, fills = replay(targets, d, '2025-01-15', '2025-03-10', FREE)
    assert list(c.index[(abs(fills) > 0).any(axis=1)]) == [pd.Timestamp('2025-03-03')]
    assert not monthly_trade_mask(pd.DatetimeIndex([])).any()


def test_monthly_prior_close_signal_and_price_are_used(monkeypatch):
    dates = pd.bdate_range('2025-01-27', '2025-02-07')
    score = pd.DataFrame(np.tile(np.arange(20.), (len(dates), 1)), index=dates)
    score.loc['2025-01-31':] *= -1
    monkeypatch.setattr(monthly.v.h, 'books_for', lambda key, panel: ({}, score, score.notna()))
    targets = monthly.targets_for({'close': score}, 'monthly')
    assert targets[4, 0] > 0 and targets[4, 19] < 0
    d = market(); target = np.tile([.5, 0.], (len(d['close']), 1))
    d['execution_vwap'].loc['2025-01-01', 'A'] = 80.
    c, _, fills = replay(target, d, '2025-01-01', '2025-01-03', replace(FREE, participation=1.))
    assert fills[0, 0] == 5000.
    assert c.nav_rub.iloc[0] == 1_100_000.


def test_monthly_borrow_is_daily_fixed_two_percent_under_stress():
    d = market(); targets = np.tile([-.5, 0.], (len(d['close']), 1))
    settings = replace(FREE, participation=1., charge_carry=True)
    a, _, _ = replay(targets, d, '2025-01-01', '2025-01-31', settings)
    d['key_rate'][:] = 99.
    b, _, _ = replay(targets, d, '2025-01-01', '2025-01-31', replace(settings, cost_multiplier=2.))
    pd.testing.assert_frame_equal(a, b)
    borrow = a.borrow_cost*a.nav_rub.shift(1, fill_value=settings.capital)
    assert np.isclose(borrow.sum(), 500_000*.02*30/365)
    assert np.isclose(borrow.loc['2025-01-06'], 500_000*.02*3/365)


def test_monthly_future_changes_cannot_change_previous_fills():
    d = market(); dates = d['close'].index
    targets = np.tile([.5, -.5], (len(dates), 1))
    a, aw, af = replay(targets, d, '2025-01-01', '2025-03-10', FREE)
    d['close'].loc['2025-02-04':] *= 2
    d['execution_vwap'].loc['2025-02-04':] *= 3
    targets[dates >= '2025-02-04'] *= -1
    b, bw, bf = replay(targets, d, '2025-01-01', '2025-03-10', FREE)
    prefix = a.index <= '2025-02-03'
    pd.testing.assert_frame_equal(a.loc[prefix], b.loc[prefix])
    np.testing.assert_array_equal(aw[prefix], bw[prefix])
    np.testing.assert_array_equal(af[prefix], bf[prefix])


def test_monthly_spec_keeps_weekly_default_and_unique_outputs():
    a = monthly.specification(); b = monthly.specification()
    assert a['config']['execution']['monthly_only'] is True
    assert a['config']['execution']['weekly_only'] is False
    assert a['config']['execution']['borrow_rate'] == .02
    assert not a['config']['stock_loan_stressed']
    assert a['config']['output_dir'] != b['config']['output_dir']
    assert a['config']['paired_h1_run_id'] != b['config']['paired_h1_run_id']
    assert monthly.weekly.specification()['config']['execution']['weekly_only'] is True
    with pytest.raises(ValueError, match='either weekly or monthly'):
        Execution(weekly_only=True, monthly_only=True).validate()
    with pytest.raises(ValueError, match='boolean'):
        Execution(monthly_only='yes').validate()
