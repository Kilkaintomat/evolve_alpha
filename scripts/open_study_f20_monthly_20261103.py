"""Additional monthly F20_SN run; retain weekly results and compare equal dates."""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import open_study_liq90_weekly_20261103 as weekly
from scripts.open_study_vwap_20261103 import Execution, replay, monthly_trade_mask, weekly_trade_mask
from alpha_view.metrics import summarize
from alpha_view.sdk import RunWriter
import numpy as np
import pandas as pd

v = weekly.v
OUT = ROOT / 'reports/open_study_f20_monthly_20261103'
FULL = '2026-10-30'
CUTS = [FULL, '2026-03-31', '2026-06-30', '2026-09-30']
PERIODS = {'2026_jan_oct': ('2026-01-01', FULL), '2026_h1': ('2026-01-01', '2026-06-30')}
SCENARIOS = {'hard': 1., 'stress2x': 2.}


def targets_for(panel, cadence):
    """Keep F20's 30% entry/50% retention rules, refresh before the trade day."""
    if cadence not in {'monthly', 'weekly'}:
        raise ValueError('Unsupported cadence')
    v.p.configure()
    _, score, universe = v.h.books_for('F20_SN', panel)
    mask = monthly_trade_mask if cadence == 'monthly' else weekly_trade_mask
    decisions = np.r_[mask(panel['close'].index)[1:], False]
    return v.h.stable_weekly_book(score, universe, enforce_universe=True, rebalance_mask=decisions)


def archived_reference():
    path = ROOT / 'reports/open_study_weekdays_alpha_view_20261103/metrics.csv'
    reference = {'signal': 'F20_SN', 'period': '2026-01-05 through 2026-10-30',
        'status': 'historical reference, not a result of the new execution model',
        'differences': 'original input handling, uncapped base universe, weight-return engine, inherited positions, old costs, no stock-loan charge'}
    if path.exists():
        frame = pd.read_csv(path)
        rows = frame[frame.key.eq('F20_SN') & frame.variant.eq('LS') & frame.period.eq('test2026')]
        if len(rows):
            reference.update(total_return=float(rows.iloc[0].total_return), source=str(path),
                             source_sha256=v.h.base.sha(path))
    return reference


def run(writer, config):
    settings = Execution(**config['execution'])
    settings.validate()
    if not settings.monthly_only or settings.borrow_rate != .02:
        raise ValueError('Monthly execution and fixed 2% stock loan are required')
    if settings.capital != config['initial_capital']:
        raise ValueError('Execution and reporting capital must match')
    folder = Path(config['output_dir'])
    folder.mkdir(parents=True, exist_ok=True)
    v.h.base.dump(folder/'protocol.json', config)
    v.h.base.dump(folder/'archived_reference.json', archived_reference())
    v.p.configure()
    (v.p.OUT/'panels').mkdir(parents=True, exist_ok=True)
    metrics, checks, prefix_checks = [], [], []
    complete = {}
    total, current = len(CUTS)*5, 0
    h1_config = dict(config, start='2026-01-01', end='2026-06-30', period='2026_h1')
    with RunWriter.create(writer.store.root, 'F20_SN · месяц и неделя · шорт 2% · январь–июнь 2026',
                         h1_config, run_id=config['paired_h1_run_id']) as h1_writer:
        writers = {'2026_jan_oct': writer, '2026_h1': h1_writer}
        for cut in CUTS:
            writer.progress(current, total, 'Датированные источники: '+cut)
            panel = pd.read_pickle(v.panel_job(cut)['path'])
            current += 1
            print('Dated panel ready:', cut, flush=True)
            for cadence in ['monthly', 'weekly']:
                targets = targets_for(panel, cadence)
                for scenario, multiplier in SCENARIOS.items():
                    costs = replace(settings, monthly_only=cadence == 'monthly', weekly_only=cadence == 'weekly',
                                    cost_multiplier=multiplier)
                    curve, held, fills = replay(targets, panel, '2026-01-01', cut, costs)
                    eid = 'F20_SN__'+cadence+'__'+scenario
                    frequency = 'M' if cadence == 'monthly' else 'W-SUN'
                    result = weekly.execution_checks(curve, held, fills, panel, costs, frequency)
                    if cut == FULL:
                        complete[eid] = (curve, pd.DataFrame(held, index=curve.index, columns=panel['close'].columns),
                                         pd.DataFrame(fills, index=curve.index, columns=panel['close'].columns))
                        for period, (start, end) in PERIODS.items():
                            c = curve.loc[start:end]
                            count = len(c)
                            checked = weekly.execution_checks(c, held[:count], fills[:count], panel, costs, frequency)
                            dest = folder/period
                            dest.mkdir(exist_ok=True)
                            c.to_parquet(dest/(eid+'.parquet'))
                            np.savez_compressed(dest/(eid+'.npz'), held_weights=held[:count], filled_shares=fills[:count],
                                                dates=c.index.astype(str).to_numpy(dtype=str),
                                                tickers=panel['close'].columns.to_numpy(dtype=str))
                            rows = v.rows_for(c)
                            label = 'F20_SN · '+('раз в месяц' if cadence == 'monthly' else 'раз в неделю')
                            label += ' · '+('жёсткие' if scenario == 'hard' else 'торговые ×2')
                            writers[period].entity(eid, label, 'alpha', {'signal': 'F20_SN', 'execution': asdict(costs),
                                'series': v.h.base.SERIES, 'cadence': cadence})
                            writers[period].append(eid, rows)
                            previous = c.nav_rub.shift(1, fill_value=settings.capital)
                            metrics.append({'period': period, 'cadence': cadence, 'scenario': scenario, 'entity_id': eid,
                                **summarize(rows, initial_capital=settings.capital), **checked,
                                'trading_rub': float((c.execution_cost*previous).sum()),
                                'borrow_rub': float((c.borrow_cost*previous).sum()),
                                'funding_rub': float((c.funding_cost*previous).sum())})
                            checks.append({'period': period, 'entity_id': eid, **checked})
                    else:
                        expected, ew, ef = complete[eid]
                        np.testing.assert_allclose(curve, expected.reindex(curve.index), rtol=1e-9, atol=1e-8,
                                                   err_msg=cut+' '+eid)
                        np.testing.assert_allclose(held, ew.reindex(index=curve.index, columns=panel['close'].columns),
                                                   rtol=1e-9, atol=1e-10)
                        full_prices = full_market['execution_vwap'].reindex(index=curve.index, columns=panel['close'].columns)
                        expected_notional = ef.reindex(index=curve.index, columns=panel['close'].columns)*full_prices
                        np.testing.assert_allclose(fills*panel['execution_vwap'].reindex(curve.index), expected_notional,
                                                   rtol=1e-9, atol=1e-6, equal_nan=True)
                        prefix_checks.append({'cut': cut, 'entity_id': eid, **result})
                    current += 1
                    writer.progress(current, total, cut+' · '+cadence+' · '+scenario)
            if cut == FULL:
                full_market = panel
        frame = pd.DataFrame(metrics)
        frame.to_csv(folder/'metrics.csv', index=False)
        pd.DataFrame(prefix_checks).to_csv(folder/'prefix_checks.csv', index=False)
        v.h.base.dump(folder/'verification.json', {'passed': True, 'execution_checks': checks,
            'prefix_checks': len(prefix_checks), 'stock_loan_annual_rate': .02,
            'stock_loan_stressed': False, 'point_in_time_data_certified': False})
        v.h.base.dump(folder/'runs.json', {period: w.run_id for period, w in writers.items()})
        for w in writers.values():
            w.progress(total, total, 'Месяц и неделя; шорт 2%; проверки истории и исполнения пройдены')
        print(frame[['period','cadence','scenario','total_return','max_abs_weight_mean','trade_days',
                     'trading_rub','borrow_rub']].to_string(index=False), flush=True)


def specification(capital=10_000_000.):
    tag = uuid.uuid4().hex[:12]
    settings = Execution(capital=capital, monthly_only=True)
    settings.validate()
    spec = v.specification(capital)
    spec.update(name='F20_SN · месяц и неделя · шорт 2% · январь–октябрь 2026',
                entrypoint='scripts.open_study_f20_monthly_20261103:run', max_seconds=2400)
    spec['config'].pop('paired_2025_run_id', None)
    spec['config'].update(start='2026-01-01', end=FULL, period='2026_jan_oct',
        execution=asdict(settings), protocol_id='open-study/liq90/f20/monthly-weekly-vwap/fixed-borrow-2pct/v1',
        paired_h1_run_id='open-study-f20-monthly-h1-'+tag, output_dir=str(OUT/tag),
        audit_report=str(OUT/tag/'verification.json'), selected=['F20_SN'],
        execution_schedule='first market session each calendar month; separate weekly control on matching dates',
        signal_schedule='prior-close F20_SN score and NAV; 30% entry and 50% retention',
        pending_orders='wait until next scheduled session, then replace with latest target',
        universe_exit='wait until next scheduled session; frozen holdings reserve position slots',
        stock_loan_annual_rate=.02, stock_loan_stressed=False, worker_processes=1,
        reference=archived_reference())
    return spec


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capital', type=float, default=10_000_000.)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    v.h.base.dump(OUT/'run_spec.json', specification(args.capital))
    print(OUT/'run_spec.json')
