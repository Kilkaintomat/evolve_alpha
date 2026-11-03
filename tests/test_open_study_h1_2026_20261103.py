"""Regression cases for the source-date leaks found in the supplied study."""
import numpy as np
import pandas as pd

from scripts.open_study_h1_2026_20261103 import dated_shares, market_asof, stable_weekly_book, restrict_universe, causal_event_score


def test_event_reference_cannot_use_future_admission_of_a_ticker():
    dates = pd.bdate_range('2024-01-01', periods=170)
    close = pd.DataFrame(100., index=dates, columns=['A', 'FUTURE'])
    close.loc[dates[:90], 'FUTURE'] = np.nan
    events = pd.DataFrame({'A': np.sin(np.arange(170)), 'FUTURE': 2.9}, index=dates)
    events.iloc[:60] = np.nan
    full = {'close': close, 'fe_ni_surp': events, 'fe_rev_accel': events}
    prefix = {k: v.iloc[:120, :1] for k, v in full.items()}
    for sid in ['E01', 'E02']:
        a = causal_event_score(prefix, sid)
        b = causal_event_score(full, sid)
        pd.testing.assert_frame_equal(a, b.iloc[:120, :1])
        assert b['FUTURE'].iloc[:149].isna().all()
        assert b['FUTURE'].iloc[149:].notna().all()
        reordered = {k: v.iloc[:, ::-1] for k, v in full.items()}
        pd.testing.assert_frame_equal(b, causal_event_score(reordered, sid).iloc[:, ::-1])


def test_shared_liquidity_universe_cap_including_equal_turnover_and_midweek_exit():
    dates=pd.bdate_range('2026-01-05',periods=5)
    names=[f'T{i:02d}' for i in range(50)]
    u=pd.DataFrame(True,index=dates,columns=names)
    med=pd.DataFrame(10.,index=dates,columns=names)
    panel=restrict_universe({'U':u,'med_value':med},40)
    assert (panel['U'].sum(axis=1)==40).all()
    assert panel['U'].iloc[:,:40].all().all()
    scores=pd.DataFrame(np.tile(np.arange(50),(5,1)),index=dates,columns=names)
    allowed=panel['U'].copy()
    allowed.loc[dates[2]:,'T39']=False
    weights=stable_weekly_book(scores,allowed,enforce_universe=True)
    assert weights[1,39]>0
    assert not weights[2:,39].any()
    assert not ((abs(weights)>1e-12)&~allowed.to_numpy()).any()
    np.testing.assert_allclose(weights.sum(axis=1),0,atol=1e-12)


def test_top90_replaces_the_old_top40_mask_for_every_alpha():
    dates=pd.bdate_range('2026-01-05',periods=3)
    names=[f'T{i:03d}' for i in range(120)]
    u=pd.DataFrame(True,index=dates,columns=names)
    med=pd.DataFrame(10_000_000.,index=dates,columns=names)
    old=u.copy();old.iloc[:,40:]=False
    panel=restrict_universe({'U':u,'U_liq':old,'med_value':med},90)
    assert (panel['U'].sum(axis=1)==90).all()
    pd.testing.assert_frame_equal(panel['U'],panel['U_liq'])
    assert panel['U'].iloc[:,40:90].all().all()
    assert not panel['U'].iloc[:,90:].any().any()


def test_weekly_ties_do_not_depend_on_future_ipo_columns_or_column_order():
    values = [[1.,-2.,2.,-1.,1.,0.,-2.,2.,0.,-2.,2.,2.,-2.,-2.,-2.,-1.,0.,1.,1.,1.]]
    a = pd.DataFrame(values, index=pd.to_datetime(['2026-01-05']), columns=[f'T{i:02d}' for i in range(20)])
    b = a.reindex(columns=[*a.columns,'NEW1','NEW2','NEW3'])
    expected = stable_weekly_book(a,a.notna())
    actual = stable_weekly_book(b,b.notna())
    np.testing.assert_array_equal(actual[:,:20],expected)
    assert not actual[:,20:].any()
    permuted = a.iloc[:,::-1]
    np.testing.assert_array_equal(stable_weekly_book(permuted,permuted.notna())[:,::-1],expected)
    numerical_ties = a.copy()
    numerical_ties.iloc[0, ::2] += 2e-16
    np.testing.assert_array_equal(stable_weekly_book(numerical_ties,numerical_ties.notna()),expected)


def test_share_counts_do_not_backfill_or_use_snapshot_early(tmp_path):
    dates = pd.to_datetime(['2026-01-05','2026-05-11','2026-05-12','2026-06-30'])
    ref = {'index_base':pd.DataFrame([
        ('2025-01-01','A',10.),('2026-07-01','A',999.),('2026-06-19','B',20.)],
        columns=['date','ticker','shares'])}
    ref['index_base']['date']=pd.to_datetime(ref['index_base']['date'])
    snapshot=pd.DataFrame([('B',pd.Timestamp('2026-05-11'),18.),('C',pd.Timestamp('2026-05-11'),30.)],
                          columns=['ticker','date','shares'])
    out=dated_shares(ref,dates,['A','B','C'],str(tmp_path),pd.Timestamp('2026-06-30'),snapshot)
    np.testing.assert_allclose(out.A,[10,10,10,10])
    np.testing.assert_allclose(out.B,[np.nan,np.nan,18,20],equal_nan=True)
    np.testing.assert_allclose(out.C,[np.nan,np.nan,30,30],equal_nan=True)
    prefix=dated_shares(ref,dates[:1],['A','B','C'],str(tmp_path),pd.Timestamp('2026-01-05'),snapshot)
    pd.testing.assert_frame_equal(prefix,out.iloc[:1])


def test_future_dividends_cannot_move_to_prefix_end_or_suspended_last_quote(tmp_path):
    root=tmp_path/'market/data'
    (root/'prices_iss').mkdir(parents=True)
    (root/'dividends').mkdir()
    (tmp_path/'dash/data').mkdir(parents=True)
    dates=pd.bdate_range('2026-01-05','2026-06-30')
    for ticker,end in [('A','2026-06-30'),('B','2026-06-10')]:
        days=dates[dates<=end]
        pd.DataFrame({'date':days,'open':100.,'high':101.,'low':99.,'close':100.,'volume':1000.,'value':100000.}).to_csv(root/'prices_iss'/(ticker+'.csv'),index=False)
    pd.DataFrame({'registry_close':['2026-07-15'],'amount':[10.],'currency':['RUB'],'split_adjusted_back_by':[1.]}).to_csv(root/'dividends/A.csv',index=False)
    pd.DataFrame({'registry_close':['2026-06-22'],'amount':[5.],'currency':['RUB'],'split_adjusted_back_by':[1.]}).to_csv(root/'dividends/B.csv',index=False)
    pd.DataFrame({'date':dates,'usdrub':80.}).to_csv(tmp_path/'dash/data/usdrub_daily.csv',index=False)
    data=market_asof(str(tmp_path/'market'),str(tmp_path/'dash'),['A','B'],pd.Timestamp('2026-06-30'))
    assert data['div'].A.sum()==0
    assert data['div'].loc['2026-06-10','B']==0
    assert data['div'].loc['2026-06-22','B']==5
    assert data['ret'].loc['2026-06-10','B']==0
