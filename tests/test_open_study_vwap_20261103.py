from dataclasses import replace
import numpy as np
import pandas as pd
import pytest
from scripts.open_study_vwap_20261103 import Execution, replay, trading_cost_bps, weekly_trade_mask


def sample(n=6, stocks=2):
    dates=pd.bdate_range('2025-01-06',periods=n)
    x=pd.DataFrame(100.,index=dates,columns=[f'S{i}' for i in range(stocks)])
    return {'close':x,'execution_vwap':x.copy(),'value':x*1e5,'med_value':x*1e5,
            'key_rate':pd.Series(20.,index=dates),'div':x*0,'U':x.notna()}


FREE=Execution(capital=1e6,participation=1,commission_bps=0,impact_coefficient=0,
               charge_spread=False,charge_carry=False)


def test_next_session_vwap_and_mark_to_close_cash_accounting():
    d=sample();w=np.zeros(d['close'].shape);w[1:,0]=.5
    d['execution_vwap'].iloc[2,0]=90
    c,held,fills=replay(w,d,d['close'].index[1],d['close'].index[-1],FREE)
    assert fills[0].sum()==0
    assert fills[1,0]==5000
    assert c.nav_rub.iloc[1]==1_050_000
    assert c.cash_rub.iloc[1]==550_000
    assert held[1,0]==500_000/1_050_000
    assert c.max_abs_weight.iloc[1]==abs(held[1]).max()


def test_missing_vwap_defers_exit_and_preserves_price_gap_loss():
    d=sample();w=np.zeros(d['close'].shape);w[:2,0]=1
    d['execution_vwap'].iloc[2:4,0]=np.nan
    d['close'].iloc[2:4,0]=np.nan
    d['close'].iloc[4:,0]=50;d['execution_vwap'].iloc[4:,0]=50
    c,held,fills=replay(w,d,d['close'].index[1],d['close'].index[-1],FREE)
    assert (fills[1:3,0]==0).all()
    assert (c.names.iloc[:3]==1).all()
    assert (c.stale_names.iloc[1:3]==1).all()
    assert c.nav_rub.iloc[3]==500_000
    assert fills[3,0]==-10_000


def test_partial_fills_cap_participation_and_frozen_stock_reserves_slot():
    d=sample(stocks=3);w=np.zeros(d['close'].shape);w[:2,0]=1;w[2:,1]=1
    d['execution_vwap'].iloc[3:5,0]=np.nan;d['close'].iloc[3:5,0]=np.nan
    settings=replace(FREE,participation=.01,max_names=1)
    c,held,fills=replay(w,d,d['close'].index[1],d['close'].index[-1],settings)
    assert fills[0,0]==1000
    assert c.participation_max.max() <= .01+1e-12
    assert c.names.max()==1
    assert not fills[2:4,1].any()
    assert c.blocked_entries.iloc[2:4].sum()==2


def test_cost_assumptions_include_illiquid_floor_impact_and_short_carry():
    settings=Execution()
    assert np.isclose(trading_cost_bps(500_000,10_000_000,.02,settings),79.72135955)
    assert trading_cost_bps(1,10_000_000,.02,settings)>=50
    assert np.isclose(trading_cost_bps(500_000,10_000_000,.02,replace(settings,cost_multiplier=2)),159.4427191)
    d=sample();w=np.zeros(d['close'].shape);w[:,0]=-.5
    c,_,_=replay(w,d,d['close'].index[1],d['close'].index[-1],replace(FREE,charge_carry=True))
    assert c.borrow_cost.iloc[0]==0
    assert c.borrow_cost.iloc[1]>0
    np.testing.assert_allclose(c.net,c.gross-c.cost,atol=1e-12)


def test_future_prices_and_targets_do_not_change_past_fills():
    d=sample();w=np.tile([.5,-.5],(6,1))
    a,aw,af=replay(w,d,d['close'].index[1],d['close'].index[-1],FREE)
    d['close'].iloc[-1]*=3;d['execution_vwap'].iloc[-1]*=2;w[-2:]*=-1
    b,bw,bf=replay(w,d,d['close'].index[1],d['close'].index[-1],FREE)
    pd.testing.assert_frame_equal(a.iloc[:-1],b.iloc[:-1])
    np.testing.assert_array_equal(aw[:-1],bw[:-1]);np.testing.assert_array_equal(af[:-1],bf[:-1])


def test_equal_order_priority_is_invariant_to_split_adjusted_units():
    d=sample(stocks=3)
    d['close'].iloc[:]=[3.,7.,11.]
    d['execution_vwap']=d['close'].copy()
    w=np.full(d['close'].shape,1/3)
    settings=replace(FREE,max_names=1)
    a,aw,_=replay(w,d,d['close'].index[1],d['close'].index[-1],settings)
    d['close'].iloc[:,0]/=100;d['execution_vwap'].iloc[:,0]/=100
    b,bw,_=replay(w,d,d['close'].index[1],d['close'].index[-1],settings)
    np.testing.assert_allclose(aw,bw,atol=1e-12)
    assert (aw[:,0]>0).all() and not aw[:,1:].any()
    np.testing.assert_allclose(a.nav_rub,b.nav_rub,atol=1e-8)


def test_netted_floating_dust_cannot_create_positions_or_consume_slots():
    d=sample();d['close'].iloc[:,0]=.001;d['execution_vwap']=d['close'].copy()
    w=np.tile([1e-16,.5],(6,1))
    c,held,fills=replay(w,d,d['close'].index[1],d['close'].index[-1],replace(FREE,max_names=1))
    assert (c.names==1).all()
    assert not held[:,0].any() and not fills[:,0].any()
    assert (held[:,1]>0).all()


def test_thin_day_caps_fills_and_carries_the_remaining_order():
    d=sample();w=np.tile([1.,0.],(6,1))
    d['value'].iloc[1,0]=2_000_000.
    settings=replace(FREE,participation=.05)
    c,_,fills=replay(w,d,d['close'].index[1],d['close'].index[-1],settings)
    # The known median is 10m, but a 2m session allows only 100k.
    np.testing.assert_allclose(fills[:3,0],[1000.,5000.,4000.])
    np.testing.assert_allclose(c.unfilled_weight.iloc[:3],[.9,.4,0.])
    assert (c.participation_max <= .05+1e-12).all()


def test_entry_and_exit_each_pay_cost_and_short_pays_calendar_weekend():
    d=sample(n=8);w=np.zeros(d['close'].shape);w[:5,0]=-.5
    settings=replace(FREE,commission_bps=10.,charge_carry=True)
    c,_,fills=replay(w,d,d['close'].index[1],d['close'].index[-1],settings)
    previous=c.nav_rub.shift(1,fill_value=settings.capital)
    costs=c.execution_cost*previous
    np.testing.assert_allclose(costs,abs(fills[:,0])*100*.001,atol=1e-9)
    assert (costs>0).sum()==2
    assert np.isclose(c.loc['2025-01-13','borrow_cost']*previous.loc['2025-01-13'],
                      500_000*.02*3/365)


@pytest.mark.parametrize('changes',[{'max_names':1.5},{'charge_spread':'false'},
                                    {'illiquid_cost_floor_bps':-1}])
def test_invalid_execution_settings_are_rejected(changes):
    with pytest.raises(ValueError):
        replace(Execution(),**changes).validate()


def test_weekly_execution_defers_partial_fills_and_midweek_exit_until_next_week():
    d=sample(n=16);w=np.tile([1.,0.],(16,1));w[7:]=0.
    settings=replace(FREE,weekly_only=True,participation=.01,charge_carry=True)
    c,held,fills=replay(w,d,d['close'].index[1],d['close'].index[-1],settings)
    traded=c.index[np.abs(fills).sum(axis=1)>0]
    assert list(traded)==[pd.Timestamp('2025-01-13'),pd.Timestamp('2025-01-20')]
    assert fills[4,0]==1000 and fills[9,0]==-1000
    assert (c.loc['2025-01-13':'2025-01-17','names']==1).all()
    assert not c.loc['2025-01-07':'2025-01-10','names'].any()


def test_weekly_session_can_be_tuesday_but_missing_stock_quote_waits_another_week():
    d=sample(n=16)
    dates=d['close'].index.drop(pd.Timestamp('2025-01-13'))
    d={k:v.reindex(dates) for k,v in d.items()}
    d['execution_vwap'].loc['2025-01-14','S0']=np.nan
    w=np.tile([.5,0.],(len(dates),1))
    c,_,fills=replay(w,d,dates[1],dates[-1],replace(FREE,weekly_only=True))
    assert list(c.index[np.abs(fills).sum(axis=1)>0])==[pd.Timestamp('2025-01-20')]
    assert weekly_trade_mask(dates)[dates.get_loc('2025-01-14')]


def test_weekly_decision_uses_previous_close_and_carry_is_not_weekly_only():
    d=sample(n=16);w=np.zeros((16,2));w[4:,0]=-.5
    settings=replace(FREE,weekly_only=True,charge_carry=True)
    c,_,fills=replay(w,d,d['close'].index[1],d['close'].index[-1],settings)
    assert fills[4,0]==-5000  # Friday's target executes Monday.
    assert (c.loc['2025-01-14':'2025-01-17','borrow_cost']>0).all()
    changed=w.copy();changed[5,0]=1.
    b,_,_=replay(changed,d,d['close'].index[1],d['close'].index[-1],settings)
    pd.testing.assert_frame_equal(c,b)  # Monday's close cannot affect its fill.


def test_short_loan_is_fixed_two_percent_despite_key_rate_and_trading_stress():
    d=sample(n=8);w=np.tile([-.5,0.],(8,1))
    settings=replace(FREE,charge_carry=True)
    a,_,_=replay(w,d,d['close'].index[1],d['close'].index[-1],settings)
    d['key_rate'][:]=99.
    b,_,_=replay(w,d,d['close'].index[1],d['close'].index[-1],replace(settings,cost_multiplier=2.))
    pd.testing.assert_frame_equal(a,b)
    previous=a.nav_rub.shift(1,fill_value=settings.capital)
    np.testing.assert_allclose((a.borrow_cost*previous).iloc[1:5],
                              500_000*.02*np.array([1,1,1,3])/365,atol=1e-9)
