"""One weekly VWAP execution session, fixed 2% stock loan, the same nine alphas."""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import open_study_liq90_vwap_20261103 as v
from scripts.open_study_vwap_20261103 import Execution, replay, weekly_trade_mask, monthly_trade_mask
from alpha_view.metrics import summarize
from alpha_view.sdk import RunWriter
import numpy as np
import pandas as pd

OUT = ROOT / 'reports/open_study_liq90_weekly_20261103'
KEYS = [*v.h.SELECTED, 'POOL_EQUAL']
SCENARIOS = {'hard': 1., 'stress2x': 2.}


def weekly_targets(panel):
    """Rank the last known close before this week's execution session.

    The timetable selects the decision row; it supplies no next-day prices or
    scores. The final unexecuted target can differ in a truncated panel, so
    causality is checked on fills and held positions, including the last bar.
    """
    v.p.configure()
    decision_days = np.r_[weekly_trade_mask(panel['close'].index)[1:], False]
    books = {}
    for key in v.h.SELECTED:
        original, score, universe = v.h.books_for(key, panel)
        sid, _ = v.h.source.split_key(key)
        if v.h.source.SIG[sid]['kind'] == 'cs':
            books[key] = v.h.stable_weekly_book(
                score, universe, enforce_universe=True, rebalance_mask=decision_days)
        else:
            # Event eligibility/expiry is observed at the last known close;
            # execution is still restricted to the shared weekly session.
            books[key] = original['weekly']
    books['POOL_EQUAL'] = sum(books.values()) / len(v.h.SELECTED)
    return books


def execution_checks(curve, held, fills, panel, settings, frequency='W-SUN'):
    dates = curve.index
    if frequency not in {'W-SUN', 'M'}:
        raise ValueError('Unsupported execution frequency')
    mask = monthly_trade_mask if frequency == 'M' else weekly_trade_mask
    allowed = pd.Series(mask(panel['close'].index), index=panel['close'].index).reindex(dates)
    traded = pd.Series((abs(fills) > 1e-12).any(axis=1), index=dates)
    assert not traded[~allowed].any()
    maximum = int(traded.groupby(dates.to_period(frequency)).sum().max())
    assert maximum <= 1
    prices = panel['execution_vwap'].reindex(dates).to_numpy()
    notional = abs(fills) * np.nan_to_num(prices)
    volume = panel['value'].reindex(dates).to_numpy()
    adv = panel['med_value'].shift(1).reindex(dates).to_numpy()
    assert not fills[~np.isfinite(prices)].any()
    assert (notional <= settings.participation * np.minimum(np.nan_to_num(volume), np.nan_to_num(adv)) + 1e-6).all()
    assert curve.names.max() <= settings.max_names and curve.universe_size.max() <= settings.max_names
    assert not traded[dates.dayofweek >= 5].any()
    np.testing.assert_allclose(curve.max_abs_weight, abs(held).max(axis=1), atol=1e-12)
    np.testing.assert_allclose(curve.net, curve.gross-curve.cost, atol=1e-12)
    np.testing.assert_allclose(curve.cost, curve.execution_cost+curve.borrow_cost+curve.funding_cost, atol=1e-12)
    np.testing.assert_allclose(settings.capital*(1+curve.net).cumprod(), curve.nav_rub, rtol=1e-12)
    previous_nav = curve.nav_rub.shift(1, fill_value=settings.capital)
    previous_shorts = np.r_[0., np.maximum(-held[:-1], 0).sum(axis=1)*curve.nav_rub.to_numpy()[:-1]]
    days = pd.Series(panel['close'].index, index=panel['close'].index).diff().dt.days.reindex(dates)
    np.testing.assert_allclose(curve.borrow_cost*previous_nav, previous_shorts*.02*days/365, atol=1e-8)
    return {'trade_days': int(traded.sum()), 'max_trade_days_per_'+('month' if frequency == 'M' else 'week'): maximum,
            'borrow_rate': .02, 'weekend_trades': 0, 'passed': True}


def explain_previous(panel, settings, folder):
    """Control the cost comparison with the previous saved signals and period."""
    v.p.configure()
    records = []
    reference = {key: v.h.books_for(key, panel)[0] for key in v.h.SELECTED}
    for key, mode in [('F20_SN', 'weekly'), ('N_QV', 'signal_trigger'), ('POOL_EQUAL', 'weekly')]:
        targets = (sum(book[mode] for book in reference.values())/len(reference)
                   if key == 'POOL_EQUAL' else reference[key][mode])
        old = v.h.curve_for(targets, panel, panel['U']).loc['2026-01-01':'2026-06-30']
        records.append({'key': key, 'mode': mode, 'stage': 'old_weight_engine_top90', 'total_return': float((1+old.net).prod()-1)})
        for stage, costs in [
            ('vwap_no_costs', replace(settings, weekly_only=False, commission_bps=0., impact_coefficient=0., charge_spread=False, charge_carry=False)),
            ('vwap_trading_only', replace(settings, weekly_only=False, charge_carry=False)),
            ('vwap_trading_and_fixed_2pct_loan', replace(settings, weekly_only=False)),
        ]:
            curve, _, _ = replay(targets, panel, '2026-01-01', '2026-06-30', costs)
            previous = curve.nav_rub.shift(1, fill_value=settings.capital)
            records.append({'key': key, 'mode': mode, 'stage': stage,
                'total_return': float(curve.nav_rub.iloc[-1]/settings.capital-1),
                'trading_rub': float((curve.execution_cost*previous).sum()),
                'borrow_rub': float((curve.borrow_cost*previous).sum()),
                'funding_rub': float((curve.funding_cost*previous).sum())})
    result = pd.DataFrame(records)
    result.to_csv(folder/'previous_result_attribution.csv', index=False)
    print(result.to_string(index=False), flush=True)


def run(writer, config):
    settings = Execution(**config['execution'])
    settings.validate()
    if not settings.weekly_only or settings.borrow_rate != .02:
        raise ValueError('This protocol requires weekly-only execution and fixed 2% stock loan')
    if settings.capital != config['initial_capital']:
        raise ValueError('Execution capital must match the reported initial capital')
    if config.get('explorer', {}).get('engine') == 'open_study_weekly_v1':
        # Full-history viewer requests keep this weekly protocol entrypoint.
        from alpha_view.open_study_engine import run as full_history_run
        return full_history_run(writer, config)
    folder = Path(config['output_dir'])
    folder.mkdir(parents=True, exist_ok=True)
    v.h.base.dump(folder/'protocol.json', config)
    v.p.configure()
    (v.p.OUT/'panels').mkdir(parents=True, exist_ok=True)
    cuts = [v.p.FULL, *[cut for cut in v.p.CUTS if cut != v.p.FULL and v.eligible_periods(cut)]]
    total = sum(len(v.eligible_periods(cut))*len(KEYS)*len(SCENARIOS)+1 for cut in cuts)
    current = 0
    full = {}
    metrics, checks, prefix_checks = [], [], []
    annual = dict(config, period='2025', start='2025-01-01', end='2025-12-31')
    with RunWriter.create(writer.store.root, 'Топ-90 · сделки раз в неделю · шорт 2% · 2025', annual,
                         run_id=config['paired_2025_run_id']) as year_writer:
        writers = {'2026_h1': writer, '2025': year_writer}
        for cut in cuts:
            result = v.panel_job(cut)
            panel = pd.read_pickle(result['path'])
            books = weekly_targets(panel)
            current += 1
            writer.progress(current, total, 'Недельные сигналы: '+cut)
            print('Weekly targets ready:', cut, flush=True)
            for period in v.eligible_periods(cut):
                start, end = v.p.PERIODS[period]
                for key in KEYS:
                    for scenario, multiplier in SCENARIOS.items():
                        costs = replace(settings, cost_multiplier=multiplier)
                        curve, held, fills = replay(books[key], panel, start, min(end, cut), costs)
                        eid = v.h.base.entity_id(key)+'__weekly_only__'+scenario
                        result = execution_checks(curve, held, fills, panel, costs)
                        token = (period, key, scenario)
                        if cut == v.p.FULL:
                            full[token] = (curve, pd.DataFrame(held, index=curve.index, columns=panel['close'].columns),
                                           pd.DataFrame(fills, index=curve.index, columns=panel['close'].columns))
                            dest = folder/period
                            dest.mkdir(exist_ok=True)
                            curve.to_parquet(dest/(eid+'.parquet'))
                            np.savez_compressed(dest/(eid+'.npz'), held_weights=held, filled_shares=fills)
                            rows = v.rows_for(curve)
                            card = summarize(rows, initial_capital=settings.capital)
                            label = ('Пул девяти альф' if key == 'POOL_EQUAL' else key.split('@')[0])
                            label += ' · раз в неделю · '+('жёсткие' if scenario == 'hard' else 'торговые ×2')
                            writers[period].entity(eid, label, 'pool' if key == 'POOL_EQUAL' else 'alpha',
                                {'signal': key, 'execution': asdict(costs), 'series': v.h.base.SERIES,
                                 'schedule': 'first market session each ISO week; prior-close signal and NAV; no other fills'})
                            writers[period].append(eid, rows)
                            previous = curve.nav_rub.shift(1, fill_value=settings.capital)
                            metrics.append({'period': period, 'key': key, 'scenario': scenario, 'entity_id': eid,
                                **card, **result, 'trading_rub': float((curve.execution_cost*previous).sum()),
                                'borrow_rub': float((curve.borrow_cost*previous).sum()),
                                'funding_rub': float((curve.funding_cost*previous).sum())})
                            checks.append({'period': period, 'entity_id': eid, **result})
                        else:
                            expected, ew, ef = full[token]
                            np.testing.assert_allclose(curve, expected.reindex(curve.index), rtol=1e-9, atol=1e-8,
                                                       err_msg=cut+' '+eid)
                            np.testing.assert_allclose(held, ew.reindex(index=curve.index, columns=panel['close'].columns), atol=1e-10, rtol=1e-9)
                            # Split-adjusted share units may differ across dated snapshots.
                            full_px = full_market['execution_vwap'].reindex(index=curve.index, columns=panel['close'].columns)
                            expected_notional = ef.reindex(index=curve.index, columns=panel['close'].columns)*full_px
                            actual_notional = fills*panel['execution_vwap'].reindex(curve.index)
                            np.testing.assert_allclose(actual_notional, expected_notional, atol=1e-6, rtol=1e-9, equal_nan=True)
                            prefix_checks.append({'cut': cut, 'period': period, 'entity_id': eid, 'passed': True})
                        current += 1
                        writer.progress(current, total, 'Проверка '+cut+' · '+key+' · '+scenario)
            if cut == v.p.FULL:
                full_market = panel
        explain_previous(full_market, settings, folder)
        frame = pd.DataFrame(metrics)
        frame.to_csv(folder/'metrics.csv', index=False)
        pd.DataFrame(prefix_checks).to_csv(folder/'prefix_checks.csv', index=False)
        v.h.base.dump(folder/'verification.json', {'passed': True, 'weekly_execution_checks': checks,
            'prefix_checks': len(prefix_checks), 'stock_loan_annual_rate': .02,
            'stock_loan_stressed': False, 'point_in_time_data_certified': False})
        v.h.base.dump(folder/'runs.json', {period: w.run_id for period, w in writers.items()})
        for w in writers.values():
            w.progress(total, total, 'Раз в неделю; шорт 2%; проверки исполнения и истории пройдены')
        print(frame[frame.key.isin(['F20_SN', 'N_QV', 'POOL_EQUAL'])][
            ['period', 'key', 'scenario', 'total_return', 'trade_days', 'trading_rub', 'borrow_rub']].to_string(index=False), flush=True)


def specification(capital=10_000_000.):
    tag = uuid.uuid4().hex[:12]
    settings = Execution(capital=capital, weekly_only=True)
    settings.validate()
    base = v.specification(capital)
    base.update(name='Топ-90 · сделки раз в неделю · шорт 2% · январь–июнь 2026',
                entrypoint='scripts.open_study_liq90_weekly_20261103:run', max_seconds=2400)
    base['config'].update(execution=asdict(settings),
        protocol_id='open-study/liq90/weekly-vwap/fixed-borrow-2pct/v1',
        paired_2025_run_id='open-study-weekly-2pct-2025-'+tag,
        output_dir=str(OUT/tag), audit_report=str(OUT/tag/'verification.json'),
        execution_schedule='first observed market session of each ISO week; all other sessions: zero fills',
        signal_schedule='last known close before weekly execution; weekly resizing to NAV',
        stock_loan_annual_rate=.02, stock_loan_stressed=False,
        pending_orders='wait until next weekly session, then replace using the latest target',
        universe_exit='deferred until the weekly session; frozen positions continue to occupy slots',
        worker_processes=1)
    return base


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capital', type=float, default=10_000_000.)
    args = parser.parse_args()
    spec = specification(args.capital)
    OUT.mkdir(parents=True, exist_ok=True)
    v.h.base.dump(OUT/'run_spec.json', spec)
    print(OUT/'run_spec.json')
