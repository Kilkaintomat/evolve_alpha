from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.prepared_b1 import PreparedBook, simulate_prepared


def test_trade_trace_preserves_returns_and_positions_cross_overnight_gap():
    dates = pd.to_datetime(['2023-01-09 17:00','2023-01-09 18:00',
                            '2023-01-10 09:00','2023-01-10 10:00'])
    ones = np.ones((4, 1))
    data = PreparedBook(dates, pd.Index(['A']), np.array([[0.],[.4],[.1],[.2]]),
                        ones.astype(bool), ones.astype(bool), ones, ones,
                        np.zeros(4))
    factor = pd.DataFrame(ones, index=dates, columns=['A'])
    opts = dict(segments=[('test', np.arange(1,4))], k=1, fee=.001,
                rebalance_every=10, absolute_adv_cap=False)
    original = simulate_prepared(data, factor, **opts)
    trace = simulate_prepared(data, factor, trace=True, **opts)
    assert trace['metrics'] == original['metrics']
    pd.testing.assert_series_equal(trace['net'], original['net'])
    assert len(trace['trades']) == 1
    trade = trace['trades'][0]
    assert trade['signal_time'] == dates[0]
    assert trade['time'] == dates[1]
    assert trace['net'].iloc[0] == pytest.approx(1/1.001-1)
    assert trace['net'].iloc[1] == pytest.approx(.1)
    assert trace['net'].iloc[2] == pytest.approx(.2)
    assert all('A' in p['holdings'] for p in trace['positions'])
    assert trace['metrics']['net_pnl'] == pytest.approx(1/1.001*1.1*1.2-1)


def test_trace_charges_terminal_exit_once():
    dates = pd.date_range('2023-01-01', periods=5, freq='h')
    ones = np.ones((5,1))
    data = PreparedBook(dates,pd.Index(['A']),np.zeros((5,1)),ones.astype(bool),
                        ones.astype(bool),ones,ones,np.zeros(5))
    result = simulate_prepared(data,pd.DataFrame(ones,index=dates,columns=['A']),
                               [('block',np.arange(1,5))],k=1,fee=.01,
                               absolute_adv_cap=False,liquidate=True,trace=True)
    assert [x['side'] for x in result['trades']] == ['buy','sell']
    assert result['trades'][-1]['reason'] == 'block_exit'
    assert result['positions'][-1]['holdings'] == {}
    assert result['metrics']['net_pnl'] == pytest.approx(.99/1.01-1)
