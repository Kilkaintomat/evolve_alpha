"""Full-history Open Study adapter, reusing the audited weekly VWAP engine."""
from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import uuid

for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[variable] = '1'

import numpy as np
import pandas as pd
from scripts import open_study_liq90_weekly_20261103 as weekly
from scripts.open_study_vwap_20261103 import Execution, replay, weekly_trade_mask, monthly_trade_mask
from .explorer import pool_id, cost_multiplier
from .metrics import summarize

v = weekly.v
ADDITIONAL = ['F03', 'F20', 'F10', 'F12', 'F02']
SIGNAL_KEYS = {key.replace('@', '_'): key for key in [*v.h.SELECTED, *ADDITIONAL]}
CANDIDATES = list(SIGNAL_KEYS)
UNIVERSES = [90, 50, 40, 20, 'original']
SCENARIOS = {'hard': 1., 'stress2x': 2.}
CAPACITY_FIELDS = ['requested_orders', 'desired_pov5_count', 'desired_adv5_count',
    'capacity_limited_orders', 'desired_pov_max', 'requested_notional', 'filled_notional',
    'unfilled_notional', 'untradable_orders', 'actual_pov5_count', 'weekend_trades']


def rows_for(curve):
    rows = v.rows_for(curve)
    for row, (_, values) in zip(rows, curve.iterrows()):
        for key in CAPACITY_FIELDS:
            if key in values: row[key] = float(values[key])
    return rows


def original_panel(panel):
    """Rebuild original eligibility before any top-N restriction, from known data."""
    panel = dict(panel)
    hist = panel['close'].notna().rolling(250, min_periods=1).sum()
    fund = panel['f_ta'].notna() | panel.get('fb_eq_p', panel['f_ta']).notna()
    panel['U'] = (panel['med_value'] >= 3e6) & (hist >= 120) & panel['close'].notna() & fund
    rank = panel['med_value'].where(panel['U']).rank(axis=1, ascending=False)
    panel['U_liq'] = panel['U'] & rank.le(40)
    return panel


def universe_panel(panel, universe):
    original = original_panel(panel)
    return original if universe == 'original' else v.h.restrict_universe(original, universe)


def execution_panel(panel, universe, signals):
    if universe != 'original': return panel
    panel = dict(panel)
    masks = [panel[v.h.source.UNIVERSES[v.h.source.split_key(SIGNAL_KEYS[s])[1]]] for s in signals]
    panel['U'] = np.logical_or.reduce(masks)
    panel['U'] = pd.DataFrame(panel['U'], index=masks[0].index, columns=masks[0].columns)
    return panel


def save_liquidity(panel, folder):
    values = panel['value'].where(panel['value'].ge(0))
    end = values.index[-1]; recent = values.loc[values.index > end-pd.DateOffset(years=2)]
    stats = {'asof': str(end.date()), 'start': str(values.index[0].date()),
        'recent_start': str((end-pd.DateOffset(years=2)).date()), 'tickers': {}}
    for ticker in values:
        stats['tickers'][ticker] = {'all': None if values[ticker].count() == 0 else float(values[ticker].mean()),
            'two_years': None if recent[ticker].count() == 0 else float(recent[ticker].mean()),
            'all_days': int(values[ticker].count()), 'two_year_days': int(recent[ticker].count())}
    atomic_json(folder / 'liquidity.json', stats)


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_suffix('.' + uuid.uuid4().hex + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + '\n')
    temporary.replace(path)


def targets_for(key, panel, cadence='weekly'):
    if cadence not in {'weekly', 'monthly'}:
        raise ValueError('Choose weekly or monthly execution before calculating')
    source_key = SIGNAL_KEYS.get(key, key)
    original, score, universe = v.h.books_for(source_key, panel)
    sid, _ = v.h.source.split_key(source_key)
    if v.h.source.SIG[sid]['kind'] == 'event':
        return original['weekly']
    mask = weekly_trade_mask if cadence == 'weekly' else monthly_trade_mask
    decisions = np.r_[mask(panel['close'].index)[1:], False]
    return v.h.stable_weekly_book(score, universe, enforce_universe=True, rebalance_mask=decisions)


def settings_for(config, universe, scenario):
    maximum = config.get('original_max_names', 1000) if universe == 'original' else universe
    costs = replace(Execution(**config['execution']), max_names=maximum, cost_multiplier=cost_multiplier(scenario))
    cadence = config['cadence']
    if cadence not in {'weekly', 'monthly'} or costs.weekly_only != (cadence == 'weekly') or costs.monthly_only != (cadence == 'monthly'):
        raise ValueError('Fixed trading method does not match execution settings')
    if costs.borrow_rate != .02:
        raise ValueError('Stock borrow must remain fixed at 2%')
    return costs


def execute(config, panel, target, entity_id, signals, universe, scenario):
    costs = settings_for(config, universe, scenario)
    panel = execution_panel(panel, universe, signals)
    attribution = {}
    curve, held, fills = replay(target, panel, config['start'], config['end'], costs, attribution=attribution)
    check = weekly.execution_checks(curve, held, fills, panel, costs, 'M' if config['cadence'] == 'monthly' else 'W-SUN')
    assert curve.names.max() <= costs.max_names and curve.universe_size.max() <= costs.max_names
    folder = Path(config['explorer']['bundle']) / 'curves'
    folder.mkdir(exist_ok=True)
    curve_path, holdings_path = folder / (entity_id + '.parquet'), folder / (entity_id + '.npz')
    temporary = folder / (uuid.uuid4().hex + '.parquet')
    curve.to_parquet(temporary)
    temporary.replace(curve_path)
    temporary = folder / (uuid.uuid4().hex + '.npz')
    np.savez_compressed(temporary, held_weights=held, traded=(abs(fills)>1e-12),
        net_returns=curve.net.to_numpy(), **attribution,
        dates=curve.index.strftime('%Y-%m-%d').to_numpy(dtype=str), tickers=panel['close'].columns.to_numpy(dtype=str))
    temporary.replace(holdings_path)
    label = ('Пул · ' + ' + '.join(SIGNAL_KEYS.get(s, s) for s in signals) if len(signals) > 1 else SIGNAL_KEYS.get(signals[0], signals[0]))
    label += (' · исходный универсум' if universe == 'original' else ' · топ-' + str(universe))
    if costs.cost_multiplier != 1: label += ' · издержки ×{:g}'.format(costs.cost_multiplier)
    meta = {'id': entity_id, 'label': label, 'kind': 'pool' if entity_id.startswith('pool.') else 'alpha',
            'revision': 1, 'metadata': {'signals': signals, 'signal': signals[0] if len(signals) == 1 else None,
                'universe_limit': universe, 'scenario': scenario, 'cadence': config['cadence'], 'holdings_path': str(holdings_path),
                'initial_capital': costs.capital, 'liquidity_path': str(Path(config['explorer']['bundle']) / 'liquidity.json'),
                'curve_path': str(curve_path), 'execution': asdict(costs), 'series': v.h.base.SERIES,
                'pool_method': 'equal mean of target positions; netting before joint VWAP execution and all costs'}}
    rows = rows_for(curve)
    atomic_json(folder / (entity_id + '.json'), {'entity': meta, 'check': check})
    return meta, rows, curve, held, fills


def compute_pool(config, universe, scenario, signals, capital=None, entity_id=None):
    """Called by a single background worker; immutable results cached on disk."""
    import fcntl
    folder = Path(config['explorer']['bundle'])
    eid = entity_id or pool_id(universe, scenario, signals)
    if capital is not None:
        config = dict(config, initial_capital=capital, execution=dict(config['execution'], capital=capital))
    with (folder / 'curves' / (eid + '.lock')).open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _compute_pool(config, universe, scenario, signals, folder, eid)


def _compute_pool(config, universe, scenario, signals, folder, eid):
    saved = folder / 'curves' / (eid + '.json')
    if saved.exists():
        entity = json.loads(saved.read_text())['entity']
        return entity, rows_for(pd.read_parquet(folder / 'curves' / (eid + '.parquet')))
    market = folder / 'market.pkl.gz'
    panel = pd.read_pickle(market if market.exists() else folder / 'market.pkl')
    with np.load(folder / ('targets_u' + str(universe) + '.npz'), allow_pickle=False) as data:
        target = np.mean([data[s] for s in signals], axis=0)
        panel['U'] = pd.DataFrame(data['universe'], index=panel['close'].index, columns=panel['close'].columns)
        panel['U_liq'] = pd.DataFrame(data['universe_liq'] if 'universe_liq' in data else data['universe'], index=panel['close'].index, columns=panel['close'].columns)
    result = execute(config, panel, target, eid, signals, universe, scenario)
    return result[:2]


def run(writer, config):
    folder = Path(config['explorer']['bundle'])
    folder.mkdir(parents=True, exist_ok=True)
    atomic_json(folder / 'protocol.json', config)
    source = Path(config['source_panel'])
    if hashlib.sha256(source.read_bytes()).hexdigest() != config['source_panel_sha256']:
        raise ValueError('Source market panel changed since submission')
    original = pd.read_pickle(source)
    market = {key: original[key] for key in ['close', 'execution_vwap', 'value', 'med_value', 'key_rate', 'div', 'U']}
    pd.to_pickle(market, folder / 'market.pkl.gz', compression='gzip')
    save_liquidity(original, folder)
    v.p.configure()
    records, checks = [], []
    complete = {}
    count = 0
    signals_all = config['explorer']['signals']; universes = config['explorer']['universes']
    total = len(universes) * (len(signals_all) + 1) * len(SCENARIOS)
    for universe in universes:
        panel = universe_panel(original, universe)
        targets = {key: targets_for(key, panel, config['cadence']) for key in signals_all}
        np.savez_compressed(folder / ('targets_u' + str(universe) + '.npz'),
                            **targets, universe=panel['U'].to_numpy(bool), universe_liq=panel['U_liq'].to_numpy(bool))
        books = [([key], targets[key]) for key in signals_all]
        books.append((signals_all, sum(targets.values()) / len(targets)))
        for signals, target in books:
            for scenario in SCENARIOS:
                eid = (pool_id(universe, scenario, signals) if len(signals) > 1 else
                       signals[0] + '.u' + str(universe) + '.' + scenario)
                entity, rows, curve, held, fills = execute(config, panel, target, eid, signals, universe, scenario)
                writer.entity(eid, entity['label'], entity['kind'], entity['metadata'])
                writer.append(eid, rows)
                records.append({'entity_id': eid, 'universe': universe, 'scenario': scenario,
                                **summarize(rows, initial_capital=config['initial_capital'])})
                checks.append({'entity_id': eid, 'passed': True})
                # Keep only base curves for independent dated prefix validation.
                if scenario == 'hard':
                    complete[eid] = (curve, held, fills)
                count += 1
                writer.progress(count, total + 3, entity['label'])
                print('Published', eid, len(rows), flush=True)
    # Compare signals, fills, weights and PnL from independently truncated input.
    prefix_checks = []
    for cut in config['prefix_cuts']:
        short = pd.read_pickle(v.panel_job(cut)['path'])
        for universe in universes:
            panel = universe_panel(short, universe)
            targets = {key: targets_for(key, panel, config['cadence']) for key in signals_all}
            books = [([key], targets[key]) for key in signals_all]
            books.append((signals_all, sum(targets.values()) / len(targets)))
            for signals, target in books:
                eid = (pool_id(universe, 'hard', signals) if len(signals) > 1 else
                       signals[0] + '.u' + str(universe) + '.hard')
                curve, held, fills = replay(target, execution_panel(panel, universe, signals), config['start'], cut, settings_for(config, universe, 'hard'))
                expected, ew, ef = complete[eid]
                np.testing.assert_allclose(curve, expected.reindex(curve.index), rtol=1e-9, atol=1e-8)
                full_w = pd.DataFrame(ew, index=expected.index, columns=original['close'].columns)
                np.testing.assert_allclose(held, full_w.reindex(index=curve.index, columns=panel['close'].columns), rtol=1e-9, atol=1e-10)
                full_notional = pd.DataFrame(ef, index=expected.index, columns=original['close'].columns) * original['execution_vwap'].reindex(expected.index)
                np.testing.assert_allclose(fills * panel['execution_vwap'].reindex(curve.index),
                    full_notional.reindex(index=curve.index, columns=panel['close'].columns), rtol=1e-9, atol=1e-6, equal_nan=True)
                prefix_checks.append({'cut': cut, 'entity_id': eid, 'passed': True})
        count += 1
        writer.progress(count, total + 3, 'Проверена обрезанная история: ' + cut)
        print('Prefix passed', cut, flush=True)
    pd.DataFrame(records).to_csv(folder / 'metrics.csv', index=False)
    atomic_json(folder / 'verification.json', {'passed': True, 'execution_checks': checks,
        'prefix_checks': prefix_checks, 'borrow_rate': .02, 'stock_borrow_stressed': False})
    atomic_json(folder / 'manifest.json', {'version': 1, 'engine': 'open_study_weekly_v1',
        'signals': signals_all, 'universes': universes, 'scenarios': list(SCENARIOS),
        'source_sha256': config['source_panel_sha256'], 'execution': config['execution'],
        'start': config['start'], 'end': config['end'], 'cadence': config['cadence']})
    writer.progress(total + 3, total + 3, f'Полная история · {len(signals_all)} альф · {len(universes)} универсумов · проверки пройдены')
