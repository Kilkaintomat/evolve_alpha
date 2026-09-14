"""Resumable retrospective attribution; selections are frozen before reporting data."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

PANEL = DATA = INPUT = OUT = TARGETS = FIT = None


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
    temp.replace(path)


def configure(input_path, output, phase):
    global INPUT, OUT
    INPUT = read(input_path)
    OUT = Path(output)
    os.environ.update(ALPHA_ROBUST_PROTOCOL='1', ALPHA_ROBUST_PHASE=phase,
                      ALPHA_ROBUST_MANIFEST=str(OUT/'base_manifest.json'),
                      ALPHA_PANEL_DIR=INPUT['panel_dir'], ALPHA_EVAL_RESAMPLE='1h',
                      ALPHA_EVAL_LAG='decide_t_trade_t1_open', ALPHA_EVAL_HORIZON_BARS='10',
                      ALPHA_ANNUAL_BARS='2458', ALPHA_TARGET_MODE='market',
                      ALPHA_MARKET_PROVIDER='imoex', ALPHA_FITNESS_PARTITION='train',
                      ALPHA_FITNESS_END='2021-12-31T23:59:59',
                      OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    os.environ.pop('ALPHA_INTRADAY_STUDY', None)
    sys.path.insert(0, INPUT['helper_dir'])
    helper = Path(INPUT['helper_dir'])/'helper.py'
    if hashlib.sha256(helper.read_bytes()).hexdigest() != INPUT['helper_sha256']:
        raise ValueError('Historical helper changed')


def init_worker(input_path, output, phase):
    global PANEL, DATA, TARGETS, FIT
    configure(input_path, output, phase)
    from foundation.panel_loader import load_panel
    from factor_portfolio.prepared_b2 import prepare_b2
    from foundation.market_series import ic_target
    from factor_research.ic_metrics import forward_return
    from foundation.development_protocol import block_indices
    PANEL = load_panel('train' if phase == 'admission' else 'train_val', include_warmup=True)
    boundary = '2022-01-01' if phase == 'admission' else INPUT['max_date_exclusive']
    if PANEL.index.get_level_values('begin').max() >= pd.Timestamp(boundary):
        raise ValueError('Panel crosses the permitted audit boundary')
    DATA = prepare_b2(PANEL)
    FIT = block_indices(DATA.book.dates, INPUT['scenarios']['exp36_epoch25']['manifest'], 'evolution')
    if phase == 'admission':
        residual = ic_target(PANEL['ret'].unstack('secid'), PANEL, beta_window_bars=250)
        TARGETS = {h: forward_return(residual, skip_bars=1, horizon_bars=h) for h in (2, 10)}


def factor_task(key, phase):
    from foundation.quality_monitor import evaluate_code
    from foundation.development_protocol import required_block_means
    from factor_research.ic_metrics import ic_series
    from factor_research.leakcheck import scan_source
    from factor_portfolio.prepared_b1 import simulate_prepared
    from factor_portfolio.prepared_b2 import simulate_prepared_b2
    started = time.monotonic()
    program = INPUT['programs'][key]
    result = dict(sha256=key, id=program['id'], source=program['source'])
    try:
        if hashlib.sha256(program['code'].encode()).hexdigest() != key:
            raise ValueError('Candidate source hash mismatch')
        findings = scan_source(program['code'])
        result['static_findings'] = findings
        if any('escapes' in f['reason'] or 'loaders' in f['reason'] for f in findings):
            raise ValueError('Candidate attempts external data access')
        b = DATA.book
        factor = evaluate_code(program['code'], PANEL, timeout_seconds=180).reindex(
            index=b.dates, columns=b.names).where(b.universe)
        if not np.isfinite(factor.to_numpy()).any():
            raise ValueError('Whole factor is missing')
        if phase == 'admission':
            factor.to_parquet(OUT/'train_factors'/f'{key}.parquet', compression='zstd')
            coverage = factor.notna().sum(axis=1).to_numpy()/np.maximum(b.universe.sum(axis=1), 1)
            variants = {}
            for horizon in (10, 2):
                ic = ic_series(factor, TARGETS[horizon], method='spearman').reindex(b.dates)
                block_means = np.array([ic.iloc[ix].mean() for _, ix in FIT])
                finite = block_means[np.isfinite(block_means)]
                sign = 1 if not len(finite) or finite.mean() >= 0 else -1
                for book in (('b1', 'b2') if horizon == 10 else ('b2',)):
                    label = f'{book}_{horizon}'
                    row = dict(sign=sign, eligible=False, block_ic=[float(x) if np.isfinite(x) else None for x in block_means])
                    try:
                        means = required_block_means(ic, coverage, b.dates,
                            INPUT['scenarios']['exp36_epoch25']['manifest'], 'evolution', segments=FIT)*sign
                        if book == 'b1':
                            sim = simulate_prepared(b, factor*sign, FIT, liquidate=True)
                        else:
                            sim = simulate_prepared_b2(DATA, factor*sign, FIT, liquidate=True,
                                n_drop=2 if horizon==10 else 1, rebalance_every=horizon,
                                rank_buffer=0 if horizon==10 else 2, annual_bars=2458)
                        if sim['net'].std() <= 1e-12:
                            raise ValueError('No TRAIN return dispersion')
                        fitness = 100*(means.mean()-.5*means.std(ddof=1))-.0025*sim['metrics']['turnover_ann']
                        row.update(eligible=True, fitness=float(fitness), train_metrics=sim['metrics'])
                    except Exception as exc:
                        row['exclusion'] = f'{type(exc).__name__}: {exc}'
                    variants[label] = row
            result.update(status='computed', variants=variants)
        else:
            reference = pd.read_parquet(OUT/'train_factors'/f'{key}.parquet')
            got = factor.reindex(index=reference.index, columns=reference.columns)
            mismatch = ~np.isclose(got, reference, equal_nan=True, rtol=1e-7, atol=1e-9)
            result['train_prefix_mismatches'] = int(mismatch.sum())
            if mismatch.any():
                raise ValueError('Adding later history changes TRAIN factor values')
            # Every selected formula gets two additional internal cutoffs. These
            # checks concern causality, never a threshold on reporting returns.
            selected = {k for arm in INPUT['scenarios'].values() for k in arm['keys']}
            if key in selected:
                checks = []
                for date in ('2017-01-01', '2020-01-01'):
                    short = PANEL[PANEL.index.get_level_values('begin') < date]
                    actual = evaluate_code(program['code'], short, timeout_seconds=180)
                    from foundation.universe import liquid_mask
                    actual = actual.where(liquid_mask(short).reindex(index=actual.index, columns=actual.columns, fill_value=False))
                    expected = factor.reindex(index=actual.index, columns=actual.columns)
                    count = int((~np.isclose(actual, expected, equal_nan=True, rtol=1e-7, atol=1e-9)).sum())
                    checks.append(dict(end_exclusive=date, mismatches=count))
                    if count:
                        raise ValueError(f'Prefix causality failed before {date}: {count} cells')
                result['internal_prefix_checks'] = checks
            factor.to_parquet(OUT/'full_factors'/f'{key}.parquet', compression='zstd')
            result['status'] = 'computed'
    except Exception as exc:
        result.update(status='error', error=f'{type(exc).__name__}: {exc}')
    result['seconds'] = time.monotonic()-started
    return result


def execute_phase(input_path, output, phase, keys):
    sub = 'train' if phase=='admission' else 'full'
    out = Path(output)
    for name in (f'{sub}_rows', f'{sub}_factors'):
        (out/name).mkdir(exist_ok=True)
    todo = [key for key in keys if not (out/f'{sub}_rows'/f'{key}.json').exists()]
    started = time.monotonic()
    with ProcessPoolExecutor(max_workers=read(input_path)['workers'], mp_context=get_context('spawn'),
            initializer=init_worker, initargs=(str(input_path), str(output), phase)) as pool:
        pending = {pool.submit(factor_task, key, phase): key for key in todo}
        for count, future in enumerate(as_completed(pending), len(keys)-len(todo)+1):
            row = future.result()
            save(out/f'{sub}_rows'/f'{row["sha256"]}.json', row)
            progress = dict(phase=sub, done=count, total=len(keys), elapsed_seconds=time.monotonic()-started)
            save(out/'progress.json', progress)
            print(sub, count, len(keys), row['status'], row['sha256'][:8], flush=True)
    return {key: read(out/f'{sub}_rows'/f'{key}.json') for key in keys}


def freeze_controls(protocol, train_rows, out):
    controls = {}
    for label in ('b1_10', 'b2_10', 'b2_2'):
        good = [key for key in protocol['seed_keys'] if train_rows[key]['status']=='computed'
                and train_rows[key]['variants'][label]['eligible']]
        good.sort(key=lambda key: (-train_rows[key]['variants'][label]['fitness'], key))
        controls[label] = dict(top32=good[:32], original_seed_count=len(protocol['seed_keys']),
                              eligible_train_count=len(good),
                              signs={key: train_rows[key]['variants'][label]['sign'] for key in protocol['seed_keys']
                                     if train_rows[key]['status']=='computed'})
    value = dict(created_at=pd.Timestamp.now(tz='UTC').isoformat(), controls=controls,
                 input_sha256=hashlib.sha256(Path(protocol['_input_path']).read_bytes()).hexdigest(),
                 test_data_opened=False, ranking='oriented TRAIN fitness only, tie-break source SHA256')
    save(out/'controls_frozen.json', value)
    return value


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--phase', choices=['factors', 'analysis'], default='factors')
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    protocol = read(args.input)
    if args.phase == 'analysis':
        from audit_hourly_attribution import analyze
        analyze(args.input, args.output)
        return
    save(args.output/'base_manifest.json', protocol['scenarios']['exp36_epoch25']['manifest'])
    keys = list(protocol['programs'])
    rows = execute_phase(args.input, args.output, 'admission', keys)
    protocol['_input_path'] = str(args.input)
    if not (args.output/'controls_frozen.json').exists():
        freeze_controls(protocol, rows, args.output)
    good = [key for key in keys if rows[key]['status']=='computed']
    execute_phase(args.input, args.output, 'test', good)
    save(args.output/'factors_finished.json', dict(train=len(keys), full=len(good),
         completed_at=pd.Timestamp.now(tz='UTC').isoformat()))


if __name__ == '__main__':
    main()
