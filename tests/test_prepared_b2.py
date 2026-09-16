import numpy as np
import pandas as pd
import pytest

from factor_portfolio.prepared_b1 import PreparedBook
from factor_portfolio.prepared_b2 import PreparedB2, simulate_prepared_b2


def fixture(n=8):
    dates=pd.date_range('2020-01-01',periods=n,freq='h')
    names=pd.Index(list('ABCDEFGH'),name='secid')
    shape=(n,8)
    book=PreparedBook(dates,names,np.zeros(shape),np.ones(shape,bool),
                      np.ones(shape,bool),np.ones(shape),np.ones(shape),np.zeros(n))
    data=PreparedB2(book,np.ones(shape),np.zeros(n))
    factor=pd.DataFrame(np.tile(np.arange(8.,0.,-1.),(n,1)),index=dates,columns=names)
    return data,factor


def test_b2_fill_lag_and_neutrality():
    data,factor=fixture()
    data.book.ret[1,0]=1.
    data.book.ret[2,0]=.1
    result=simulate_prepared_b2(data,factor,[('test',np.arange(1,4))],fee=0.,trace=True)
    assert result['net'].iloc[0]==0.
    assert result['net'].iloc[1]==pytest.approx(.1/6)
    first=result['positions'][0]
    assert first['gross']==pytest.approx(1.)
    assert first['net_exposure']==pytest.approx(0.,abs=1e-12)
    assert all(t['signal_time']==data.book.dates[0] for t in result['trades'])


def test_b2_fee_ledger_and_first_drawdown():
    data,factor=fixture()
    result=simulate_prepared_b2(data,factor,[('test',np.arange(1,5))],trace=True)
    expected=1/(1+.0003)
    assert result['equity'].iloc[0]==pytest.approx(expected)
    assert result['metrics']['max_drawdown']==pytest.approx(1-expected)
    for row,equity in zip(result['positions'],result['equity']):
        assert row['cash']+sum(row['holdings'].values())==pytest.approx(equity)
    np.testing.assert_allclose(result['net'],result['gross_returns']-result['fee_returns'],atol=1e-12)
    assert sum(t['fee'] for t in result['trades'])==pytest.approx(1-expected)


def test_b2_current_universe_cannot_change_current_fill():
    data,factor=fixture()
    original=simulate_prepared_b2(data,factor,[('test',np.arange(1,4))],fee=0.,trace=True)
    data.book.universe[1,:]=False
    changed=simulate_prepared_b2(data,factor,[('test',np.arange(1,4))],fee=0.,trace=True)
    assert original['positions'][0]==changed['positions'][0]


def test_b2_start_is_flat_with_warmup_panel():
    data,factor=fixture()
    data.book.ret[:5,0]=.1
    result=simulate_prepared_b2(data,factor,[('test',np.arange(5,8))],fee=0.,trace=True)
    assert result['net'].eq(0.).all()
    assert all(t['time']>=data.book.dates[5] for t in result['trades'])


def test_b2_suspension_is_not_a_fictitious_fill():
    data,factor=fixture()
    factor.iloc[1:]=factor.iloc[1:].to_numpy()[:,::-1]
    data.book.tradeable[2,0]=False
    result=simulate_prepared_b2(data,factor,[('test',np.arange(1,4))],fee=0.,trace=True,rebalance_every=1,suspension_policy="block")
    assert not any(t['time']==data.book.dates[2] for t in result['trades'])
    assert result['metrics']['untradeable_rebalances']==1
    assert 'A' in result['positions'][1]['holdings']
    terminal=simulate_prepared_b2(data,factor,[('test',np.arange(1,3))],liquidate=True)
    assert terminal['metrics']['unresolved_exit_count']==1
    assert not terminal['metrics']['liquidated_at_block_end']


def test_b2_failed_projection_does_not_commit_membership(monkeypatch):
    import factor_portfolio.prepared_b2 as module
    data,factor=fixture()
    monkeypatch.setattr(module,'membership_weights',lambda *args:(np.zeros(8),False,0.))
    result=simulate_prepared_b2(data,factor,[('test',np.arange(1,4))],rebalance_every=1,trace=True)
    assert result['net'].eq(0.).all()
    assert result['metrics']['unconverged_rebalances']==3
    assert result['trades']==[]
    assert all(not p['holdings'] for p in result['positions'])


def test_b2_terminal_commission_and_block_restart():
    data,factor=fixture()
    result=simulate_prepared_b2(data,factor,[('first',np.arange(1,4)),('second',np.arange(4,7))],liquidate=True,trace=True)
    expected=1/(1+.0003)*(1-.0003)
    assert result['equity'].iloc[-1]==pytest.approx(expected**2)
    assert all(row['net_pnl']==pytest.approx(expected-1) for row in result['blocks'])
    assert not result['positions'][2]['holdings']
    assert not result['positions'][-1]['holdings']
