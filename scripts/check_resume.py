#!/usr/bin/env python
"""Reject a resume that would mix different data or scoring rules in one archive."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src')]


def check(meta_path, panel_dir, pool):
    from panel_fingerprint import run_stamp
    import alpha_factors.validate as v
    import foundation.universe as u
    from foundation import splits
    meta = json.loads(Path(meta_path).read_text())
    errors = []
    from alpha_runtime.cell_archive import policy
    if meta.get('cell_archive', {"capacity": 1}) != policy():
        errors.append('cell capacity, similarity threshold or archive implementation changed')
    if meta.get('random_seed') != int(os.getenv('ALPHA_RANDOM_SEED', '42')):
        errors.append('random seed changed or missing in legacy run')
    stamp = run_stamp(ROOT, panel_dir)
    from foundation.panel_contract import verify_certificate
    verify_certificate(panel_dir, required=True)
    digest = stamp['panel']['digest']
    if meta.get('evaluation_contract') != stamp['evaluation_contract']:
        errors.append('evaluation implementation changed or legacy archive lacks its contract')
    if (meta.get('panel') or {}).get('unit_contract') != stamp['panel']['unit_contract']:
        errors.append('price-unit contract changed')
    if digest != (meta.get('panel') or {}).get('digest'):
        errors.append('panel contents or panel path changed')
    constants = {
        'ALPHA_TK_TOPK': v.TK_TOPK, 'ALPHA_TK_NDROP': v.TK_NDROP, 'ALPHA_TK_FEE': v.TK_FEE,
        'ALPHA_TURNOVER_PENALTY': v.TURNOVER_PENALTY, 'ALPHA_MARTIN_LAMBDA_D': v.MARTIN_LAMBDA_D,
        'ALPHA_BOOK_CAPITAL': u.BOOK_CAPITAL_RUB, 'ALPHA_ADV_PARTICIPATION': u.PARTICIPATION,
        'ALPHA_MAX_WEIGHT': u.MAX_WEIGHT, 'ALPHA_UNIVERSE_MAX_NAMES': u.MAX_NAMES,
        'ALPHA_UNIVERSE_MIN_ADV': u.MIN_ADV_RUB, 'ALPHA_UNIVERSE_ADV_WINDOW': u.ADV_WINDOW,
        'ALPHA_UNIVERSE_MIN_HISTORY': u.MIN_HISTORY_BARS, 'ALPHA_UNIVERSE_MIN_TRADED': u.MIN_TRADED_FRAC,
    }
    for key, value in constants.items():
        prior = (meta.get('constants') or {}).get(key)
        if prior is not None and float(prior) != float(value):
            errors.append(f'{key}: {prior} -> {value}')
    for key in ('TRAIN_END', 'VAL_START', 'VAL_END', 'TEST_START', 'TEST_END', 'SIM_START'):
        prior = (meta.get('runtime_env') or {}).get('ALPHA_' + key)
        if prior and str(getattr(splits, key).date()) != prior:
            errors.append('period changed: ' + key)
    old_grid = (meta.get('runtime_env') or {}).get('ALPHA_ARCHIVE_GRID')
    if old_grid and json.loads(old_grid) != json.loads(os.getenv('ALPHA_ARCHIVE_GRID', '[8,10,6]')):
        errors.append('archive grid changed')
    snap = Path(meta_path).parent / 'initial_seeds'
    if snap.is_dir():
        old = {p.name: p.read_bytes() for p in snap.glob('*.py')}
        new = {p.name: p.read_bytes() for p in (ROOT / 'src/seed_pools' / pool).glob('*.py')}
        if old != new:
            errors.append('initial seed source changed')
    if errors:
        raise ValueError('resume rejected: ' + '; '.join(errors) + '; use a new experiment number')
    print('resume: data, scoring settings, periods, grid, random seed and initial seeds match')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--meta', required=True)
    ap.add_argument('--panel-dir', required=True)
    ap.add_argument('--seeds', required=True)
    args = ap.parse_args()
    try:
        check(args.meta, args.panel_dir, args.seeds)
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
