"""Reproduce the frozen exp35 test and export an auditable trade/overnight trace."""
from __future__ import annotations

import hashlib
import json
import os
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

from factor_portfolio.prepared_b1 import prepare_book, simulate_prepared
from foundation.panel_loader import load_panel
from foundation.quality_monitor import evaluate_code, equal_rank_blend
from foundation.universe import liquid_mask
from alpha_pipeline.observed_engine import write_json_atomic

_PANEL = None
_MASK = None

def prepare_worker():
    global _PANEL, _MASK
    _PANEL = load_panel('train_val', include_warmup=True)
    _MASK = liquid_mask(_PANEL)

def ranked_member(item):
    code, sign = item
    return (evaluate_code(code, _PANEL)*sign).where(_MASK).rank(axis=1,pct=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=8)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    exp = root/'experiments/exp_35'
    output = root/'reports/review'
    frozen = json.loads((exp/'robust/frozen_selection.json').read_text())
    # Membership was fixed by the historical run. No selection or fitting below.
    os.environ['ALPHA_ROBUST_PHASE'] = 'test'
    panel = load_panel('train_val', include_warmup=True)
    cache = output/'frozen_test_blend.parquet'
    members = []
    for row in frozen['selected']:
        code = (exp/'all_elites'/row['id']/'strategy.py').read_text()
        if hashlib.sha256(code.encode()).hexdigest() != row['code_sha256']:
            raise ValueError('Frozen factor changed')
        members.append((code, row['sign']))
    if cache.exists():
        blend = pd.read_parquet(cache)
    else:
        blend = None
        with ProcessPoolExecutor(max_workers=args.workers, mp_context=get_context('spawn'),
                                 initializer=prepare_worker) as pool:
            # Ordered reduction preserves the exact historical floating-point sum.
            for n, rank in enumerate(pool.map(ranked_member, members), 1):
                blend = rank if blend is None else blend.add(rank,fill_value=0)
                print('FACTOR',n,len(frozen['selected']),flush=True)
        blend = blend/len(frozen['selected'])
        blend.to_parquet(cache)
    book = prepare_book(panel)
    ix = np.flatnonzero((book.dates>=pd.Timestamp('2023-01-01')) & (book.dates<pd.Timestamp('2025-01-01')))
    result = simulate_prepared(book,blend,[('test_2023_2024',ix)],liquidate=True,trace=True)
    original = pd.read_csv(exp/'robust/test_curves.csv',index_col=0,parse_dates=True)
    difference = float(np.max(np.abs(result['net'].to_numpy()-original['net'].to_numpy())))
    if not np.allclose(result['net'],original['net'],rtol=1e-12,atol=1e-12):
        raise AssertionError(f'Historical backtest does not reproduce: {difference}')
    trades = pd.DataFrame(result['trades'])
    opens = panel['open']
    trades['open_price'] = [float(opens.get((r.time,r.symbol),np.nan)) for r in trades.itertuples()]
    trades['notional_rub'] = trades['notional']*1e6
    trades['fee_rub'] = trades['fee']*1e6
    volume = panel['volume']
    trades['bar_volume'] = [float(volume.get((r.time,r.symbol),np.nan)) for r in trades.itertuples()]
    trades.to_csv(output/'exp35_trade_ledger.csv',index=False)
    positions = pd.DataFrame(result['positions'])
    positions['n_positions'] = positions['holdings'].map(len)
    positions['symbols'] = positions['holdings'].map(lambda x:', '.join(x))
    positions['gap_hours'] = positions['time'].diff().dt.total_seconds()/3600
    positions['net_return'] = result['net'].to_numpy()
    positions['equity_rub'] = positions['equity']*1e6
    positions['cash_rub'] = positions['cash']*1e6
    positions.drop(columns='holdings').to_csv(output/'exp35_position_timeline.csv',index=False)
    sample = positions.loc[positions['time']<pd.Timestamp('2023-01-10')].drop(columns='holdings')
    sample.to_csv(output/'overnight_example.csv',index=False)
    trades.loc[trades['time']<pd.Timestamp('2023-01-10')].to_csv(output/'trade_example.csv',index=False)
    write_json_atomic(output/'execution_reproduction.json',{
        'source_exp':35,'frozen_selected':len(frozen['selected']),
        'test_bars':len(ix),'max_abs_return_difference':difference,
        'historical_returns_reproduced':True,'trade_events':len(trades),
        'overnight_transitions':int((positions['gap_hours']>1).sum()),
        'median_positions':float(positions['n_positions'].median()),
        'median_cash_fraction':float((positions['cash']/positions['equity']).median()),
        'trades_without_positive_bar_volume':int((~(trades['bar_volume']>0)).sum()),
        'metrics':result['metrics'],
    })
    print('TRADE_TRACE_DONE',difference,flush=True)


if __name__=='__main__':
    main()
