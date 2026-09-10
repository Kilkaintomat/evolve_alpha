"""Freeze the original pool baseline using exp35 TRAIN eligibility, before test access."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from alpha_pipeline.observed_engine import write_json_atomic


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--programs', type=Path, required=True)
    parser.add_argument('--baseline-exp', type=int, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = root / 'experiments' / f'exp_{args.baseline_exp}'
    if output.exists():
        raise FileExistsError('Baseline experiment is already reserved')
    programs = json.loads(args.programs.read_text())
    seeds = [p for p in programs if p['source'] == 'seed']
    if len(seeds) != 448:
        raise ValueError('Expected the exact 448 initial candidates from exp35')
    eligible = [p for p in seeds if p['metrics'].get('is_valid') == 1]
    output.mkdir(parents=True)
    for p in eligible:
        folder = output / 'all_elites' / p['id'][:8]
        folder.mkdir(parents=True)
        (folder / 'strategy.py').write_text(p['code'])
        write_json_atomic(folder / 'metrics.json', p['metrics'])
    write_json_atomic(output / 'exp_meta.json', {'programs_stored': len(seeds)})
    specification = {
        'kind': 'original_seed_pool_baseline', 'source_experiment': 35,
        'baseline_experiment': args.baseline_exp,
        'initial_candidates': len(seeds), 'train_eligible': len(eligible),
        'selection': 'Same frozen blocked admission, FDR, clustering and equal rank weights as exp35',
        'fdr_trials': len(seeds), 'selection_max_factors': 32,
        'test_start': '2023-01-01', 'test_end_exclusive': '2025-01-01',
        'test_used_for_selection': False,
        'pool': [{'id': p['id'], 'name': p.get('name'),
                  'code_sha256': hashlib.sha256(p['code'].encode()).hexdigest(),
                  'train_eligible': p['metrics'].get('is_valid') == 1} for p in seeds],
    }
    write_json_atomic(output / 'comparison_spec.json', specification)
    print(json.dumps({k:v for k,v in specification.items() if k != 'pool'}, indent=2))


if __name__ == '__main__':
    main()
