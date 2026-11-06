"""Optional research adapter: cached, jointly executed pools and saved holdings.

The HTTP API accepts signal IDs, never Python entrypoints or filesystem paths.
Existing SDK-only runs do not need this adapter or its numpy/pandas dependencies.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import threading

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='alpha-pool')
_jobs = {}
_lock = threading.Lock()


def pool_id(universe, scenario, signals):
    return '.'.join(['pool', 'u' + str(universe), scenario, *sorted(set(signals))])


def parse_pool(entity_id, config):
    parts = entity_id.split('.')
    explorer = config.get('explorer', {})
    if len(parts) < 4 or parts[0] != 'pool' or parts[1] not in ['u' + str(n) for n in explorer.get('universes', [])]:
        raise KeyError('Unknown pool')
    universe, scenario, signals = int(parts[1][1:]), parts[2], parts[3:]
    if scenario not in explorer.get('scenarios', []) or not signals or len(signals) != len(set(signals)):
        raise ValueError('Invalid pool selection')
    if any(s not in explorer.get('signals', []) for s in signals) or entity_id != pool_id(universe, scenario, signals):
        raise ValueError('Unknown or noncanonical pool signals')
    return universe, scenario, signals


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
    # Sparse daily weights retain zeros implicitly; the denominator is ALL days.
    daily = []
    for row in weights:
        active = np.flatnonzero(abs(row) > 1e-12)
        daily.append([[int(i), float(row[i])] for i in active])
    return {'available': True, 'tickers': tickers, 'dates': dates, 'weights': daily,
            'basis': 'end-of-session weight / NAV; zero-position days included; pool positions netted'}


def derived(store, run, entity_id):
    config = run['config']
    if config.get('explorer', {}).get('engine') != 'open_study_weekly_v1':
        raise KeyError('This run has no pool execution adapter')
    universe, scenario, signals = parse_pool(entity_id, config)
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
            future = _executor.submit(compute_pool, config, universe, scenario, signals)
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
