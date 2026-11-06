"""Optional research adapter: cached, jointly executed pools and saved holdings.

The HTTP API accepts signal IDs, never Python entrypoints or filesystem paths.
Existing SDK-only runs do not need this adapter or its numpy/pandas dependencies.
"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import csv
import hashlib
import base64
import gzip
import json
import math
import re
from pathlib import Path
import threading
from .metrics import calmar_ratio

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='alpha-pool')
_jobs = {}
_lock = threading.Lock()


@lru_cache(maxsize=8)
def _summaries(path, modified):
    with Path(path).open() as stream:
        result = {}
        for row in csv.DictReader(stream):
            values = {}
            for key, value in row.items():
                if key in {'entity_id', 'universe', 'scenario'}: continue
                number = float(value) if value else None
                values[key] = number if number is None or math.isfinite(number) else None
            # Older published summaries predate Calmar. Derive it in memory,
            # preserving both their files and the cheap overview endpoint.
            if 'cagr' in values and 'max_drawdown' in values:
                values['calmar'] = calmar_ratio(values['cagr'], values['max_drawdown'])
            result[row['entity_id']] = values
        return result


def saved_summary(config, entity_id, required):
    """Completed explorer runs already published exact full-history metrics."""
    if not config.get('explorer', {}).get('capacity'): return None
    path = Path(config['explorer']['bundle'])/'metrics.csv'
    if not path.exists(): return None
    summary = _summaries(str(path), path.stat().st_mtime_ns).get(entity_id)
    return summary if summary is not None and set(required).issubset(summary) else None


def pool_id(universe, scenario, signals, capital=None):
    result = '.'.join(['pool', 'u' + str(universe), scenario, *sorted(set(signals))])
    return result + ('.c' + str(int(capital)) if capital is not None else '')


def cost_multiplier(scenario):
    """Canonical cost tokens: hundredths of base trading costs, from 0 to 10."""
    if scenario in {'hard', 'stress2x'}:
        return 1.0 if scenario == 'hard' else 2.0
    if re.fullmatch(r'cost(0|[1-9][0-9]{0,3})', scenario):
        hundredths = int(scenario[4:])
        if hundredths <= 1000 and hundredths not in {100, 200}:
            return hundredths / 100
    raise ValueError('Trading cost multiplier must be 0..10, in steps of 0.01')


def valid_scenario(scenario, config):
    try:
        cost_multiplier(scenario)
    except ValueError:
        return False
    return scenario in config.get('explorer', {}).get('scenarios', []) or bool(config.get('explorer', {}).get('capacity'))


def parse_pool(entity_id, config):
    parts = entity_id.split('.')
    explorer = config.get('explorer', {})
    if len(parts) < 4 or parts[0] != 'pool' or parts[1] not in ['u' + str(n) for n in explorer.get('universes', [])]:
        raise KeyError('Unknown pool')
    universe = 'original' if parts[1] == 'uoriginal' else int(parts[1][1:])
    scenario, signals = parts[2], parts[3:]
    if not valid_scenario(scenario, config) or not signals or len(signals) != len(set(signals)):
        raise ValueError('Invalid pool selection')
    if any(s not in explorer.get('signals', []) for s in signals) or entity_id != pool_id(universe, scenario, signals):
        raise ValueError('Unknown or noncanonical pool signals')
    return universe, scenario, signals


def parse_request(entity_id, config):
    parts = entity_id.split('.')
    capital = None
    if parts[-1].startswith('c') and parts[-1][1:].isdigit():
        capital = int(parts.pop()[1:])
        if not config.get('explorer', {}).get('capacity') or not 10_000 <= capital <= 1_000_000_000:
            raise ValueError('Capital must be 10,000..1,000,000,000 RUB in a capacity-enabled run')
        if entity_id != '.'.join(parts) + '.c' + str(capital):
            raise ValueError('Noncanonical capital')
    base = '.'.join(parts)
    if base.startswith('pool.'):
        universe, scenario, signals = parse_pool(base, config)
    else:
        if len(parts) != 3: raise KeyError('Unknown alpha')
        signal, token, scenario = parts
        universe, scenario, signals = parse_pool('.'.join(['pool', token, scenario, signal]), config)
    return universe, scenario, signals, capital


def artifact(config, path):
    root = Path(config['explorer']['bundle']).resolve()
    target = Path(path).resolve()
    if not target.is_relative_to(root):
        raise ValueError('Research artifact is outside this run bundle')
    return target


def holdings(config, meta):
    path = meta.get('metadata', {}).get('holdings_path')
    if not path or not config.get('explorer'):
        return {'available': False}
    import numpy as np
    with np.load(artifact(config, path), allow_pickle=False) as data:
        weights = data['held_weights']
        tickers = data['tickers'].tolist()
        dates = data['dates'].tolist()
        returns = data['stock_returns'] if 'stock_returns' in data else None
        traded = data['traded'] if 'traded' in data else None
        cash = data['cash_returns'].tolist() if 'cash_returns' in data else None
        net = data['net_returns'].tolist() if 'net_returns' in data else None
    # Sparse daily weights retain zeros implicitly; the denominator is ALL days.
    daily = []
    for day, row in enumerate(weights):
        active = abs(row) > 1e-12
        if returns is not None: active |= (returns[day] != 0) | traded[day]
        daily.append([[int(i), float(row[i]), float(returns[day, i]), bool(traded[day, i])]
                      if returns is not None else [int(i), float(row[i])] for i in np.flatnonzero(active)])
    liquidity_path = meta.get('metadata', {}).get('liquidity_path')
    liquidity = json.loads(artifact(config, liquidity_path).read_text()) if liquidity_path and Path(liquidity_path).exists() else None
    result = {'available': True, 'tickers': tickers, 'dates': dates, 'weights': daily,
            'attribution_available': returns is not None, 'cash_returns': cash, 'net_returns': net, 'liquidity': liquidity,
            'basis': 'end-of-session weight / NAV; zero-position days included; pool positions netted'}
    if config.get('explorer', {}).get('capacity'):
        packed = gzip.compress(json.dumps(result, separators=(',', ':'), allow_nan=False).encode(), compresslevel=3)
        return {'encoding': 'gzip-json', 'data': base64.b64encode(packed).decode()}
    return result


def derived(store, run, entity_id):
    config = run['config']
    if config.get('explorer', {}).get('engine') != 'open_study_weekly_v1':
        raise KeyError('This run has no pool execution adapter')
    universe, scenario, signals, capital = parse_request(entity_id, config)
    bundle = Path(config['explorer']['bundle'])
    manifest = bundle / 'manifest.json'
    if not manifest.exists():
        return None
    fingerprint = hashlib.sha256(manifest.read_bytes()).hexdigest()
    key = (str(store.root), run['id'], fingerprint, entity_id)
    with _lock:
        future = _jobs.get(key)
        if future is None:
            from .open_study_engine import compute_pool
            future = _executor.submit(compute_pool, config, universe, scenario, signals, capital, entity_id)
            _jobs[key] = future
            # Only evict finished jobs; durable artifacts remain available.
            for old in list(_jobs):
                if len(_jobs) <= 16:
                    break
                if old != key and _jobs[old].done():
                    del _jobs[old]
    if not future.done():
        return None
    return future.result()
