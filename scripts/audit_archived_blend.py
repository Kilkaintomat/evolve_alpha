"""Separate changed factor numerics from execution using an archived fixed blend."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
import audit_hourly_factors as audit


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--audit',type=Path,required=True)
    root=parser.parse_args().audit
    audit.init_worker(root/'audit_input.json',root/'analysis','test')
    from factor_portfolio.prepared_b2 import simulate_prepared_b2
    from factor_portfolio.prepared_b1 import metric_card
    factor=pd.read_parquet(root/'evidence/exp36_archived_blend.parquet')
    b=audit.DATA.book;ix=np.flatnonzero((b.dates>='2014-01-01')&(b.dates<'2025-01-01'))
    result=simulate_prepared_b2(audit.DATA,factor,[('full',ix)],liquidate=False,annual_bars=2458)
    expected=pd.read_csv(root/'evidence/exp36_archived_equity.csv',index_col=0,parse_dates=True)['equity']
    assert expected.index.equals(result['equity'].index)
    same=bool(np.allclose(expected,result['equity'],rtol=1e-10,atol=1e-12))
    audit.save(root/'evidence/exp36_archived_blend_replay.json',dict(
        full_metrics=result['metrics'],
        test_metrics=metric_card(result['net'].loc['2023':'2024'],annual_bars=2458),
        all_curve_points_match=same,
        maximum_equity_difference=float(np.max(np.abs(expected-result['equity']))),
        n_bars=len(expected), old_blend_used_for_diagnosis_only=True))
    print('archived_blend_replay',same,result['metrics']['net_pnl'],flush=True)


if __name__=='__main__':main()
