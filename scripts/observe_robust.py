#!/usr/bin/env python3
"""Persistent offline checkpoint observer. Opens TRAIN only, never legacy validation."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd

from alpha_pipeline.observed_engine import write_json_atomic
from foundation.portfolio_evaluation import prepare_evaluation_book
from factor_research.ic_metrics import forward_return
from foundation.development_protocol import load_manifest
from foundation.market_series import ic_target
from foundation.panel_loader import load_panel
from foundation.quality_monitor import (equal_rank_blend, evaluate_code, plateau_diagnostic,
                                       quality_ratios, role_quality, select_train_candidates)

ROOT = Path(__file__).resolve().parents[1]


def configure_contract(exp):
    """Resolve candidate imports against this run's frozen helper, as its DAG does."""
    meta = json.loads((exp/'run_meta.json').read_text())
    if 'fitness_book' in meta:
        os.environ['ALPHA_FITNESS_BOOK'] = meta['fitness_book']
    contract = Path(meta['contract_dir']).resolve()
    if not contract.is_relative_to(ROOT) or not (contract/'helper.py').is_file():
        raise ValueError('Observer requires the frozen contract inside this repository')
    sys.path.insert(0, str(contract))
    return contract


def report_checkpoint(snapshot, panel, book, target, manifest, cache):
    if snapshot['manifest_sha256'] != manifest['sha256']:
        raise ValueError('Checkpoint protocol differs from observer protocol')
    candidates = select_train_candidates(snapshot, manifest['monitor_top_n'])
    rows, errors, factors = [], [], []
    for program in candidates:
        code = program['code']
        key = hashlib.sha256((code + manifest['sha256']).encode()).hexdigest()
        try:
            if key not in cache:
                f = evaluate_code(code, panel).reindex(index=book.dates, columns=book.names).where(book.universe)
                inside = role_quality(f, book, target, manifest, 'evolution')
                sign = 1 if inside['rank_ic'] >= 0 else -1
                if sign < 0:
                    f = -f
                    inside = role_quality(f, book, target, manifest, 'evolution')
                factors.append(f)
                outside = role_quality(f, book, target, manifest, 'admission')
                cache[key] = (f, inside, outside, sign)
            else:
                f, inside, outside, sign = cache[key]
                factors.append(f)
            rows.append({'id': program['id'], 'fitness': program['metrics']['fitness'],
                         'code_sha256': hashlib.sha256(code.encode()).hexdigest(),
                         'sign': sign, 'evolution': inside, 'admission': outside,
                         'oos_is_ratios': quality_ratios(inside, outside)})
        except Exception as exc:
            errors.append({'id': program['id'], 'error': repr(exc)})
    # Do not silently choose a different ensemble by dropping validation failures.
    ensemble = None
    if factors and len(factors) == len(candidates):
        blend = equal_rank_blend(factors)
        try:
            inside = role_quality(blend, book, target, manifest, 'evolution')
            outside = role_quality(blend, book, target, manifest, 'admission')
            ensemble = {'evolution': inside, 'admission': outside,
                        'oos_is_ratios': quality_ratios(inside, outside)}
        except Exception as exc:
            errors.append({'id': 'ensemble', 'error': repr(exc)})
    simulation_errors = []
    for row in rows:
        for role in ('evolution', 'admission'):
            if row[role].get('simulation_error'):
                simulation_errors.append({'id': row['id'], 'role': role,
                                          'error': row[role]['simulation_error']})
    for role in ('evolution', 'admission'):
        if (ensemble or {}).get(role, {}).get('simulation_error'):
            simulation_errors.append({'id': 'ensemble', 'role': role,
                                      'error': ensemble[role]['simulation_error']})
    return {'epoch': snapshot['epoch'], 'snapshot_time': snapshot['captured_at_utc'],
            'reported_at_utc': pd.Timestamp.now(tz='UTC').isoformat(),
            'manifest_sha256': manifest['sha256'], 'n_trials': snapshot['n_trials'],
            'archive_size': len(snapshot['archive_ids']),
            'candidate_ids_fixed_on_train': [p['id'] for p in candidates],
            'candidates': rows, 'errors': errors, 'simulation_errors': simulation_errors,
            'ensemble': ensemble,
            'test_data_opened': False, 'feeds_evolution': False,
            'fitness_book': os.environ.get('ALPHA_FITNESS_BOOK', 'b1')}


def update_curve(out):
    reports = [json.loads(p.read_text()) for p in sorted(out.glob('epoch_*.json'))]
    rows = []
    for report in reports:
        row = {k: report[k] for k in ('epoch', 'n_trials', 'archive_size')}
        row['candidate_errors'] = len(report['errors'])
        row['simulation_errors'] = len(report.get('simulation_errors', []))
        for role, metrics in (report.get('ensemble') or {}).items():
            for metric in ('rank_ic', 'sharpe', 'sharpe_excess_ruonia', 'cagr', 'max_drawdown'):
                if metric in metrics:
                    row[f'{role}_{metric}'] = metrics[metric]
        rows.append(row)
    frame = pd.DataFrame(rows)
    frame.to_csv(out/'quality_curve.csv', index=False)
    chart = ''
    if not frame.empty and 'evolution_rank_ic' in frame:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
        for ax, metric in zip(axes, ('rank_ic', 'sharpe')):
            for role in ('evolution', 'admission'):
                column = f'{role}_{metric}'
                if column in frame:
                    ax.plot(frame['epoch'], frame[column], marker='o', label=role)
            ax.axhline(0, color='grey', linewidth=.6)
            ax.set_ylabel(metric)
            ax.legend()
            ax.grid(alpha=.2)
        axes[-1].set_xlabel('Completed epochs')
        fig.suptitle('Fixed TRAIN-ranked ensemble; admission does not feed evolution')
        fig.tight_layout()
        fig.savefig(out/'quality_curve.png')
        plt.close(fig)
        chart = '<img style="max-width:100%" src="quality_curve.png">'
    plateau = plateau_diagnostic(reports)
    write_json_atomic(out/'plateau.json', plateau)
    (out/'report.html').write_text('<meta charset="utf-8"><h1>Quality every 5 epochs</h1>'
        '<p>Fixed top 16 by TRAIN fitness. Admission is reporting only during evolution. '
        'No automatic stopping or epoch selection. Missing ensembles indicate failed evaluation; '
        'factors are never replaced based on admission performance.</p>' + chart + frame.to_html(index=False)
        + '<pre>' + html.escape(json.dumps(plateau, indent=2)) + '</pre>')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--exp', type=int, required=True)
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    exp = ROOT/'experiments'/f'exp_{args.exp}'
    configure_contract(exp)
    checkpoints, out = exp/'checkpoints', exp/'monitor'
    out.mkdir(parents=True, exist_ok=True)
    os.environ['ALPHA_ROBUST_PHASE'] = 'admission'
    manifest = load_manifest()
    panel = book = target = None
    cache = {}
    while True:
        for path in sorted(checkpoints.glob('epoch_*.json')):
            if (out/path.name).exists():
                continue
            if panel is None:
                panel = load_panel('train', include_warmup=True)
                book = prepare_evaluation_book(panel)
                target = forward_return(ic_target(panel['ret'].unstack('secid'), panel, beta_window_bars=250))
            snapshot = json.loads(path.read_text())
            report = report_checkpoint(snapshot, panel, book, target, manifest, cache)
            write_json_atomic(out/path.name, report)
            update_curve(out)
            print('QUALITY_CHECKPOINT', snapshot['epoch'], 'errors', len(report['errors']),
                  'simulation_errors', len(report['simulation_errors']), flush=True)
            # Bound memory; at most 16 newly evaluated matrices per checkpoint.
            if len(cache) > 32:
                cache.clear()
        if not args.watch or (checkpoints/'engine_finished.json').exists():
            update_curve(out)
            write_json_atomic(out/'observer_finished.json', {'reports': len(list(out.glob('epoch_*.json'))),
                              'finished_at_utc': pd.Timestamp.now(tz='UTC').isoformat()})
            return
        time.sleep(15)


if __name__ == '__main__':
    main()
