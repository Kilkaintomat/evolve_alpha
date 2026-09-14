"""Compare fixed evolved sets and TRAIN seed controls under identical diagnostics.

Only cached factors are read. Nothing is selected using reporting performance.
The original audit is immutable; outputs live in a separate directory.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from pathlib import Path

from audit_hourly_factors import init_worker, read, save
from audit_hourly_attribution import arm_task


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    root, out = args.audit.resolve(), args.output.resolve()
    if out == root / 'analysis':
        raise ValueError('Use a new output directory')
    out.mkdir(parents=True, exist_ok=True)
    protocol = read(root / 'audit_input.json')
    frozen = read(root / 'analysis/controls_frozen.json')
    for name in ('full_rows', 'full_factors', 'base_manifest.json'):
        target = out / name
        original = root / 'analysis' / name
        if not target.exists():
            target.symlink_to(original, target_is_directory=original.is_dir())
        if target.resolve() != original.resolve():
            raise ValueError(f'Unexpected cache source: {target}')
    arms = {}
    for name, spec in protocol['scenarios'].items():
        arms[name] = {**spec, 'historical_blend': 'centered', 'control': False}
    for family, control in frozen['controls'].items():
        book, horizon = family.split('_')
        template = protocol['scenarios']['exp39' if horizon == '2' else 'exp36_epoch25']
        arms[family + '_seed_top32'] = dict(
            book=book, manifest=template['manifest'], keys=control['top32'],
            signs=control['signs'], selection='Previously frozen TRAIN Top32',
            historical_blend='centered', control=False, partial_allowed=False)
    plan = dict(arms=arms, selection_changed=False, all_blends='centered',
                new_llm_calls=0, test_ranking_used=False,
                source_audit=str(root), workers=args.workers,
                full_pool_leave_one_out=False)
    if (out / 'plan.json').exists() and read(out / 'plan.json') != plan:
        raise ValueError('An existing diagnostic plan differs')
    save(out / 'plan.json', plan)
    done = {}
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=get_context('spawn'),
                             initializer=init_worker,
                             initargs=(str(root / 'audit_input.json'), str(out), 'test')) as pool:
        futures = {}
        for name, arm in arms.items():
            result = out / 'arms' / name / 'result.json'
            if result.exists():
                done[name] = read(result)
            else:
                futures[pool.submit(arm_task, name, arm)] = name
        for future in as_completed(futures):
            name, result = future.result()
            done[name] = result
            save(out / 'progress.json', dict(done=len(done), total=len(arms), last=name))
            print('DONE', name, len(done), '/', len(arms), flush=True)
    save(out / 'comparison.json', done)
    print('ROBUSTNESS_FINISHED', len(done), flush=True)


if __name__ == '__main__':
    main()
