"""Economic invariants for threshold execution, rather than a scheduled rebalance."""
import numpy as np
import pandas as pd

from scripts.open_study_strength_20261103 import trigger_book, simulate


def sample():
    dates=pd.bdate_range('2025-01-06',periods=8)
    z=pd.DataFrame(np.tile([1.2,1.3,1.4,-1.2,-1.3,-1.4,0.,0.,0.,0.],(len(dates),1)),index=dates)
    return z,z.notna()


def test_midweek_strength_event_executes_next_open_and_charges_full_turnover():
    z,u=sample()
    # Wednesday: an existing long weakens; a new name becomes strong.
    z.loc[z.index[2]:,0]=.4
    z.loc[z.index[2]:,6]=1.1
    w=trigger_book(z,u,u)
    d={'ret':z*0,'cost':z*0+10}
    curve=simulate(w,d,'base')
    assert np.allclose(w[0],w[1]), 'No scheduled daily trade with unchanged membership'
    assert w[2,0]==0 and w[2,6]>0
    assert curve.turn.iloc[2]==0, 'No execution at the decision-day open'
    assert np.isclose(curve.turn.iloc[3],2/3), 'Sell old + buy new: full notional'
    assert np.isclose(curve.cost.iloc[3],(2/3)*.001)
    assert np.isclose(curve.net.iloc[3],-curve.cost.iloc[3])
    assert (curve.index.dayofweek<5).all()


def test_hysteresis_prevents_retrading_weak_entries_and_future_cannot_change_past():
    z,u=sample()
    z.iloc[1:,0]=.7       # Existing long retained below entry, above exit.
    z.iloc[1:,6]=.9       # Weak new name must not enter.
    w=trigger_book(z,u,u)
    assert (w[:,0]>0).all() and (w[:,6]==0).all()
    assert np.allclose(w,w[0])
    changed=z.copy();changed.iloc[5:]*=-2
    replay=trigger_book(changed,u,u)
    np.testing.assert_array_equal(replay[:5],w[:5])
    np.testing.assert_allclose(w.sum(axis=1),0,atol=1e-12)
    np.testing.assert_allclose(np.abs(w).sum(axis=1),2.)


def test_no_forced_positions_when_every_signal_is_weak():
    z,u=sample()
    w=trigger_book(z*.1,u,u)
    assert np.count_nonzero(w)==0
    # Removing eligibility forces closure, even if the raw signal stays strong.
    u.iloc[2:,0]=False
    w=trigger_book(z,u,u)
    assert np.count_nonzero(w[2:])==0, 'Cannot keep an unhedged side below minimum book size'
