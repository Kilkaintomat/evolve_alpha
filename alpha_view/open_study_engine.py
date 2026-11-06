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
from .explorer import pool_id
from .metrics import summarize

v = weekly.v
CANDIDATES = ['F03', 'F20', 'F10', 'F12', 'F02']
UNIVERSES = [90, 50, 40, 20]
SCENARIOS = {'hard': 1., 'stress2x': 2.}


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_suffix('.' + uuid.uuid4().hex + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + '\n')
    temporary.replace(path)


def targets_for(key, panel, cadence='weekly'):
    if cadence not in {'weekly', 'monthly'}:
        raise ValueError('Choose weekly or monthly execution before calculating')
    _, score, universe = v.h.books_for(key, panel)
    mask = weekly_trade_mask if cadence == 'weekly' else monthly_trade_mask
    decisions = np.r_[mask(panel['close'].index)[1:], False]
    return v.h.stable_weekly_book(score, universe, enforce_universe=True, rebalance_mask=decisions)


def settings_for(config, universe, scenario):
    costs = replace(Execution(**config['execution']), max_names=universe, cost_multiplier=SCENARIOS[scenario])
    cadence = config['cadence']
    if cadence not in {'weekly', 'monthly'} or costs.weekly_only != (cadence == 'weekly') or costs.monthly_only != (cadence == 'monthly'):
        raise ValueError('Fixed trading method does not match execution settings')
    if costs.borrow_rate != .02:
        raise ValueError('Stock borrow must remain fixed at 2%')
    return costs


def execute(config, panel, target, entity_id, signals, universe, scenario):
    costs = settings_for(config, universe, scenario)
    curve, held, fills = replay(target, panel, config['start'], config['end'], costs)
    check = weekly.execution_checks(curve, held, fills, panel, costs, 'M' if config['cadence'] == 'monthly' else 'W-SUN')
    assert curve.names.max() <= universe and curve.universe_size.max() <= universe
    folder = Path(config['explorer']['bundle']) / 'curves'
    folder.mkdir(exist_ok=True)
    curve_path, holdings_path = folder / (entity_id + '.parquet'), folder / (entity_id + '.npz')
    temporary = folder / (uuid.uuid4().hex + '.parquet')
    curve.to_parquet(temporary)
    temporary.replace(curve_path)
    temporary = folder / (uuid.uuid4().hex + '.npz')
    np.savez_compressed(temporary, held_weights=held,
        dates=curve.index.strftime('%Y-%m-%d').to_numpy(dtype=str), tickers=panel['close'].columns.to_numpy(dtype=str))
    temporary.replace(holdings_path)
    label = ('Пул · ' + ' + '.join(signals) if len(signals) > 1 else signals[0])
    label += ' · топ-' + str(universe) + (' · издержки ×2' if scenario == 'stress2x' else '')
    meta = {'id': entity_id, 'label': label, 'kind': 'pool' if entity_id.startswith('pool.') else 'alpha',
            'revision': 1, 'metadata': {'signals': signals, 'signal': signals[0] if len(signals) == 1 else None,
                'universe_limit': universe, 'scenario': scenario, 'cadence': config['cadence'], 'holdings_path': str(holdings_path),
                'curve_path': str(curve_path), 'execution': asdict(costs), 'series': v.h.base.SERIES,
                'pool_method': 'equal mean of target positions; netting before joint VWAP execution and all costs'}}
    rows = v.rows_for(curve)
    atomic_json(folder / (entity_id + '.json'), {'entity': meta, 'check': check})
    return meta, rows, curve, held, fills


def compute_pool(config, universe, scenario, signals):
    """Called by a single background worker; immutable results cached on disk."""
    import fcntl
    folder = Path(config['explorer']['bundle'])
    eid = pool_id(universe, scenario, signals)
    with (folder / 'curves' / (eid + '.lock')).open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _compute_pool(config, universe, scenario, signals, folder, eid)


def _compute_pool(config, universe, scenario, signals, folder, eid):
    saved = folder / 'curves' / (eid + '.json')
    if saved.exists():
        entity = json.loads(saved.read_text())['entity']
        return entity, v.rows_for(pd.read_parquet(folder / 'curves' / (eid + '.parquet')))
    market = folder / 'market.pkl.gz'
    panel = pd.read_pickle(market if market.exists() else folder / 'market.pkl')
    with np.load(folder / ('targets_u' + str(universe) + '.npz'), allow_pickle=False) as data:
        target = np.mean([data[s] for s in signals], axis=0)
        panel['U'] = pd.DataFrame(data['universe'], index=panel['close'].index, columns=panel['close'].columns)
        panel['U_liq'] = panel['U'].copy()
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
    v.p.configure()
    records, checks = [], []
    complete = {}
    count = 0
    total = len(UNIVERSES) * (len(CANDIDATES) + 1) * len(SCENARIOS)
    for universe in UNIVERSES:
        panel = v.h.restrict_universe(original, universe)
        targets = {key: targets_for(key, panel, config['cadence']) for key in CANDIDATES}
        np.savez_compressed(folder / ('targets_u' + str(universe) + '.npz'),
                            **targets, universe=panel['U'].to_numpy(bool))
        books = [([key], targets[key]) for key in CANDIDATES]
        books.append((CANDIDATES, sum(targets.values()) / len(targets)))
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
        for universe in UNIVERSES:
            panel = v.h.restrict_universe(short, universe)
            targets = {key: targets_for(key, panel, config['cadence']) for key in CANDIDATES}
            books = [([key], targets[key]) for key in CANDIDATES]
            books.append((CANDIDATES, sum(targets.values()) / len(targets)))
            for signals, target in books:
                eid = (pool_id(universe, 'hard', signals) if len(signals) > 1 else
                       signals[0] + '.u' + str(universe) + '.hard')
                curve, held, fills = replay(target, panel, config['start'], cut, settings_for(config, universe, 'hard'))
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
        'signals': CANDIDATES, 'universes': UNIVERSES, 'scenarios': list(SCENARIOS),
        'source_sha256': config['source_panel_sha256'], 'execution': config['execution'],
        'start': config['start'], 'end': config['end'], 'cadence': config['cadence']})
    writer.progress(total + 3, total + 3, 'Полная история · 4 юниверса · 2 сценария · проверки пройдены')
