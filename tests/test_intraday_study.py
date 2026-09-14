import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.prepared_b1 import PreparedBook
from factor_portfolio.prepared_b2 import PreparedB2, simulate_prepared_b2
from foundation.portfolio_evaluation import B2EvaluationBook, execution_parameters, simulate_evaluation
from foundation.cost_stress import admission_cost_stress

ROOT=Path(__file__).resolve().parents[1]


def fixture(n=8):
    dates=pd.date_range('2020-01-01',periods=n,freq='h')
    names=pd.Index(list('ABCDEFGH'),name='secid');shape=(n,8)
    book=PreparedBook(dates,names,np.zeros(shape),np.ones(shape,bool),np.ones(shape,bool),
                      np.ones(shape),np.ones(shape),np.zeros(n))
    return PreparedB2(book,np.ones(shape),np.zeros(n)),pd.DataFrame(
        np.tile(np.arange(8.,0.,-1.),(n,1)),index=dates,columns=names)


def register(tmp_path, monkeypatch):
    from foundation.development_protocol import make_manifest
    m=make_manifest();m.pop('sha256')
    m.update(planned_epochs=35,horizon_bars=2,rebalance_bars=2,
             execution=dict(top_k=3,n_drop=1,rebalance_every=2,fee=.0003,rank_buffer=2),
             selection_stress_fee=.0006,short_borrow_cost_modeled=False)
    m['sha256']=hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()
    p=tmp_path/'manifest.json';p.write_text(json.dumps(m))
    for k,v in dict(ALPHA_INTRADAY_STUDY='1',ALPHA_ROBUST_PROTOCOL='1',ALPHA_ROBUST_MANIFEST=str(p),
                    ALPHA_EVAL_HORIZON_BARS='2',ALPHA_TK_REBALANCE='2').items():monkeypatch.setenv(k,v)
    return m


def test_two_bar_schedule_and_next_open_signal():
    data,f=fixture(7)
    f.iloc[1:]=f.iloc[1:].to_numpy()[:,::-1]
    r=simulate_prepared_b2(data,f,[('block',np.arange(1,6))],rebalance_every=2,n_drop=1,trace=True)
    allowed=set(data.book.dates[[1,3,5]])
    assert all(x['time'] in allowed for x in r['trades'])
    assert any(x['time']==data.book.dates[3] for x in r['trades'])
    assert all(x['signal_time']==data.book.dates[data.book.dates.get_loc(x['time'])-1] for x in r['trades'])


def test_rank_buffer_prevents_marginal_rank_churn():
    data,f=fixture(5)
    # C slips from rank 3 to rank 4, staying inside the retention band.
    f.iloc[1:,2]=4.9
    plain=simulate_prepared_b2(data,f,[('block',np.arange(1,5))],rebalance_every=1,n_drop=1,rank_buffer=0,trace=True)
    buffered=simulate_prepared_b2(data,f,[('block',np.arange(1,5))],rebalance_every=1,n_drop=1,rank_buffer=2,trace=True)
    assert plain['metrics']['n_rebalances']==2
    assert buffered['metrics']['n_rebalances']==1
    assert buffered['turnover'].sum()<plain['turnover'].sum()
    assert buffered['equity'].iloc[-1]>plain['equity'].iloc[-1]


def test_overnight_positions_cash_and_gap_are_carried_without_borrow_charge():
    data,f=fixture(5)
    dates=pd.to_datetime(['2020-01-03 15:00','2020-01-03 16:00','2020-01-06 10:00','2020-01-06 11:00','2020-01-06 12:00'])
    data.book.dates=dates;f.index=dates;data.book.ret[2,0]=.1
    r=simulate_prepared_b2(data,f,[('block',np.arange(1,5))],rebalance_every=2,trace=True,fee=0.)
    assert r['net'].iloc[1]==pytest.approx(.1/6)
    assert r['positions'][1]['cash']==r['positions'][0]['cash']
    assert 'A' in r['positions'][1]['holdings']
    np.testing.assert_allclose(r['net'],r['long_returns']+r['short_returns']-r['fee_returns'],atol=1e-12)
    assert not any(t['time']==dates[2] for t in r['trades'])


def test_stress_can_reject_small_profit_after_base_fee():
    data,f=fixture(5);data.book.ret[2,0]=.006
    book=B2EvaluationBook(data);segments=[('block',np.arange(1,5))]
    base=simulate_evaluation(book,f,segments,liquidate=True)
    stress=admission_cost_stress(book,f,segments,{'selection_stress_fee':.0006})
    assert base['metrics']['net_pnl']>0
    assert stress['stress_block_pnl'][0]<0
    assert not stress['stress_cost_pass']
    assert stress['borrow_cost_modeled'] is False


def test_manifest_controls_both_fitness_and_admission(tmp_path,monkeypatch):
    m=register(tmp_path,monkeypatch);data,f=fixture()
    r=simulate_evaluation(B2EvaluationBook(data),f)
    assert all(r['metrics'][key]==value for key,value in m['execution'].items())
    monkeypatch.setenv('ALPHA_EVAL_HORIZON_BARS','10')
    with pytest.raises(ValueError,match='disagree'):execution_parameters()


def test_old_book_does_not_activate_new_rules(monkeypatch):
    monkeypatch.delenv('ALPHA_INTRADAY_STUDY',raising=False)
    assert execution_parameters()==dict(top_k=3,n_drop=2,rebalance_every=10,fee=.0003,rank_buffer=0)
    assert admission_cost_stress(None,None,None,{})=={}


def test_model_contract_matches_intraday_execution(tmp_path,monkeypatch):
    m=register(tmp_path,monkeypatch)
    spec=importlib.util.spec_from_file_location('intraday_builder',ROOT/'scripts/build_run_contract.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    out=tmp_path/'contract'
    info=module.build_contract(fitness='f2_ic',pool='alpha_448_hourly',out=out,
        src=module.DEFAULT_SRC,contour='intraday_hour',fitness_book='b2')
    text=(out/'task_description.txt').read_text()
    assert 'forward return over 2 bars' in text
    assert 'every 2 trading bars' in text
    assert 'best/worst 5 ranks' in text
    assert 'no forced end-of-day close' in text
    assert 'borrowing costs' in text
    assert 'stress fee' not in text
    assert 'test_start' not in text
    assert 'forward return over 10 bars' not in text
    assert info['robust_protocol_sha256']==m['sha256']
