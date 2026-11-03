"""Independent checks of published metrics, actual holdings and VWAP fills."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import sys
import json

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
import requests
from scripts import open_study_liq90_vwap_20261103 as v


def main():
    audit=json.loads((v.OUT/'verification.json').read_text())
    runs=json.loads((v.OUT/'runs.json').read_text())
    assert audit['source_prefix_checks']==120 and audit['execution_prefix_checks']==200
    D=pd.read_pickle(v.p.OUT/'panels'/(v.p.FULL+'.pkl'))
    capital=float(audit['capital_assumed_rub']);checks=[]
    for period,run_id in runs.items():
        response=requests.get(audit['base_url']+'/api/runs/'+run_id,timeout=30)
        response.raise_for_status();payload=response.json()
        assert payload['run']['status']=='completed',payload['run']['status']
        metrics=pd.read_csv(v.OUT/period/'metrics.csv').set_index('entity_id')
        assert len(metrics)==len(payload['entities'])==40
        for entity in payload['entities']:
            eid=entity['id'];expected=metrics.loc[eid]
            folder=v.OUT/'execution'/v.p.FULL/period
            c=pd.read_parquet(folder/(eid+'.parquet'))
            positions=np.load(folder/(eid+'.npz'))
            held,fills=positions['held_weights'],positions['filled_shares']
            for key,value in entity['metrics'].items():
                if key not in expected:continue
                if value is None:assert pd.isna(expected[key]),(eid,key)
                else:np.testing.assert_allclose(value,expected[key],atol=1e-8,rtol=1e-10,err_msg=eid+' '+key)
            np.testing.assert_allclose(expected.max_abs_weight_mean,abs(held).max(axis=1).mean(),atol=1e-12)
            np.testing.assert_allclose(expected.holdings_mean,(abs(held)>1e-12).sum(axis=1).mean(),atol=1e-12)
            assert expected.universe_max<=90 and (abs(held)>1e-12).sum(axis=1).max()<=90
            px=D['execution_vwap'].reindex(c.index).to_numpy()
            volume=D['value'].reindex(c.index).to_numpy()
            adv=D['med_value'].shift(1).reindex(c.index).to_numpy()
            assert not (fills[~np.isfinite(px)]!=0).any()
            notionals=abs(fills)*np.nan_to_num(px)
            assert (notionals<=.05*np.minimum(np.nan_to_num(volume),np.nan_to_num(adv))+1e-6).all()
            np.testing.assert_allclose(c.net,c.gross-c.cost,atol=1e-12)
            np.testing.assert_allclose(c.cost,c.execution_cost+c.borrow_cost+c.funding_cost,atol=1e-12)
            np.testing.assert_allclose(capital*(1+c.net).cumprod(),c.nav_rub,rtol=1e-12)
            assert (c.index.dayofweek<5).all()
            assert c.index.min()>=pd.Timestamp(v.p.PERIODS[period][0])
            assert c.index.max()<=pd.Timestamp(v.p.PERIODS[period][1])
            checks.append({'period':period,'entity_id':eid,'bars':len(c),'all_checks_passed':True})
    audit.update(api_reconciliation_pending=False,api_reconciliation_passed=True,entities_checked=checks)
    v.h.base.dump(v.OUT/'verification.json',audit)
    print('Verified 80 entities, 120 signal prefix checks, 200 VWAP execution prefix checks.')
    print(pd.read_csv(v.OUT/'metrics.csv').query("key == 'POOL_EQUAL'")[
        ['period','mode','scenario','total_return','sharpe','max_drawdown','holdings_mean','max_abs_weight_mean','costs_total','borrow_total','stale_position_days']].to_string(index=False))


if __name__=='__main__':main()
