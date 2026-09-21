"""Generic CPCV runner with atomic split×method×configuration resume.

Inputs: registry methods and FoldData. Outputs: immutable atoms, manifests, paths.
Contract: AGENT_PLAN.md CPCV. No clustering or combiner dispatch in runner.
"""
from __future__ import annotations
import hashlib
import json
import multiprocessing
import os
import re
import shutil
import uuid
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import importlib.metadata
import numpy as np
import pandas as pd

from . import paths
from .cpcv_methods import REGISTRY, create, validate_predictions
from .cpcv_split import build_cpcv, assemble_path, index_hash
from .cpcv_evaluate import evaluate_path, distribution, paired_contrasts


def clean(value):
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [clean(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if isinstance(value, (pd.Timestamp, Path)):
        return str(value)
    return value


def canonical(value):
    return json.dumps(clean(value), sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + '\n'


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def write_json(path, value):
    paths.atomic_write_text(path, canonical(value))


def write_frame(path, frame):
    paths.atomic_write_with(path, lambda handle: frame.to_parquet(handle, index=True))


def read_json(path):
    return json.loads(paths.guard_read(path).read_text())


def file_hash(path):
    h = hashlib.sha256()
    with paths.guard_read(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def source_hashes():
    sources = list((paths.SRC_DIR / 'clasters').glob('*.py')) + [paths.RUN_PY]
    for directory in ('factor_portfolio', 'factor_research', 'foundation'):
        sources.extend((paths.REPO_ROOT / 'src' / directory).glob('*.py'))
    return {paths.rel(p): file_hash(p) for p in sorted(sources)}


def run_root(run_id):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', run_id):
        raise ValueError('unsafe run id')
    return paths.guard_write(paths.ARTIFACTS_DIR / 'cpcv' / run_id)


def atom_id(split, method, cell):
    return f'{split}__{method}__{cell["config_id"]}'


def atom_ready(root, name, expected):
    directory = root / 'atoms' / name
    if not directory.exists():
        return False
    meta = read_json(directory / 'atom.json')
    if meta['fingerprint'] != expected:
        raise ValueError(f'incompatible atom fingerprint: {name}')
    for filename, digest in meta['files'].items():
        if Path(filename).name != filename or file_hash(directory / filename) != digest:
            raise ValueError(f'corrupt atom: {name}/{filename}')
    return True


# Number of atoms being computed at once; read by methods that size a thread pool.
LANES_VAR = 'CPCV_PARALLEL_LANES'


def pid_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def compute_atom(cfg, train, test, seed, root, fp, split_id, method, cell):
    """Fit one atom and publish it atomically.  Identical in serial and parallel runs."""
    name = atom_id(split_id, method, cell)
    fitted = create(method, cfg=cfg, cell=cell).fit(train, seed=seed)
    state_before = canonical(fitted.diagnostics())
    score = fitted.predict(test)
    validate_predictions(score, test.features.index)
    if canonical(fitted.diagnostics()) != state_before:
        raise ValueError('predict mutated fitted state')
    draft = paths.ensure_dir(root / f'.draft_{uuid.uuid4().hex}')
    try:
        write_json(draft/'diagnostics.json', fitted.diagnostics())
        write_frame(draft/'scores.parquet', score)
        write_json(draft/'atom.json', {'fingerprint': fp, 'split_id': split_id,
                   'combiner': method, 'config_id': cell['config_id'],
                   'files': {p.name: file_hash(p) for p in sorted(draft.iterdir())}})
        os.rename(draft, paths.guard_write(root/'atoms'/name))
    finally:
        if draft.exists():
            shutil.rmtree(draft)
    return name


# Set in the parent immediately before the pool forks.  Children inherit the split's
# heavy objects instead of receiving them through pickle, which is what makes
# per-atom parallelism affordable at all.
FORK_CONTEXT: dict = {}


def forked_atom(method, cell):
    ctx = FORK_CONTEXT
    return compute_atom(ctx['cfg'], ctx['train'], ctx['test'], ctx['seed'],
                        ctx['root'], ctx['fp'], ctx['split_id'], method, cell)


def status(root):
    manifest = read_json(root / 'run_manifest.json')
    done = sum(atom_ready(root, name, manifest['fingerprint']) for name in manifest['atoms'])
    return {'run_id': manifest['run_id'], 'planned': len(manifest['atoms']), 'complete': done,
            'pending': len(manifest['atoms'])-done, 'locked': (root/'lock').exists(),
            'last_error': read_json(root/'status.json').get('last_error') if (root/'status.json').exists() else None}


def run(cfg, fold, t1, *, methods, cells, run_id, input_hashes=None, panel=None,
        progress=print, max_atoms=None, atom_progress=None, report_progress=None,
        workers=1):
    spec = cfg['cpcv']
    geometry = build_cpcv(fold.features.index, t1, n=spec['n_groups'], k=spec['n_test_groups'],
                          embargo_bars=spec['embargo_bars'])
    if not methods or len(set(methods)) != len(methods) or not cells:
        raise ValueError('explicit unique methods and cells required')
    for method in methods:
        create(method, cfg=cfg, cell=cells[0])
    if len({c['config_id'] for c in cells}) != len(cells):
        raise ValueError('duplicate configuration ids')
    feature_hash = hashlib.sha256(pd.util.hash_pandas_object(fold.features).values.tobytes()).hexdigest()
    version_names = ['numpy', 'pandas', 'scipy', 'scikit-learn', 'pyarrow']
    # Optional methods may have an additional numerical engine.  Pinning its version
    # in the immutable run manifest is necessary for a reproducible resume.
    if 'yetirank' in methods:
        version_names.append('catboost')
    versions = {name: importlib.metadata.version(name) for name in version_names}
    identity = {'config': cfg, 'input_hashes': input_hashes or {}, 'features_sha256': feature_hash,
                'target_sha256': hashlib.sha256(pd.util.hash_pandas_object(fold.target).values.tobytes()).hexdigest(),
                'intervals_sha256': hashlib.sha256(pd.util.hash_pandas_object(t1).values.tobytes()).hexdigest(),
                'feature_columns': list(fold.features.columns), 'sources': source_hashes(),
                'methods': {m: REGISTRY[m][0] for m in methods}, 'cells': cells,
                'versions': versions, 'threads': {v: os.environ.get(v) for v in paths.THREAD_VARS},
                'book_enabled': panel is not None}
    fp = fingerprint(identity)
    root = run_root(run_id)
    paths.ensure_dir(root)
    planned = [atom_id(s.split_id, m, c) for s in geometry.splits for c in cells for m in methods]
    manifest = dict(identity, run_id=run_id, fingerprint=fp, atoms=planned, seed=spec['seed'],
                    n=geometry.n, k=geometry.k, splits=len(geometry.splits), phi=geometry.phi,
                    theta=geometry.theta, embargo_bars=geometry.embargo_bars,
                    label_horizon_bars=spec['label_horizon_bars'],
                    label_interval_source='fixed decision-bar + shift on historical calendar',
                    library_selection_warning='strong 263 was preselected using 2023-2024; conditional library assessment',
                    interpretation='scenario OOS, not historically executable walk-forward')
    if (root/'run_manifest.json').exists():
        if read_json(root/'run_manifest.json')['fingerprint'] != fp:
            raise ValueError('incompatible run fingerprint; choose a new run id')
    lock = paths.guard_write(root/'lock')
    if lock.exists():
        holder = lock.read_text().strip()
        if holder.isdigit() and pid_alive(int(holder)):
            raise ValueError(f'run {run_id} is locked by running process {holder}')
        lock.unlink()
        progress(f'removed stale lock left by process {holder or "unknown"}')
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.write(descriptor, str(os.getpid()).encode())
    os.close(descriptor)
    computed = 0
    def log(message):
        progress(message)
        with paths.guard_write(root/'run.log').open('a') as handle:
            handle.write(message+'\n')
    try:
        if not (root/'run_manifest.json').exists():
            write_json(root/'run_manifest.json', manifest)
            write_json(root/'splits.json', [geometry.split_manifest(s) for s in geometry.splits])
            counts = []
            for s in geometry.splits:
                row = geometry.split_manifest(s)
                counts.append({'split_id': s.split_id, 'test_groups': str(s.test_groups),
                               **{f'{phase}_{kind}': row[phase][kind] for phase in
                                  ('train_before','train_purged','train','test') for kind in ('dates','rows')}})
            write_frame(root/'splits.parquet', pd.DataFrame(counts))
            write_frame(root/'groups.parquet', pd.DataFrame({'begin':geometry.dates, 'group':geometry.groups}))
            write_frame(root/'path_assignment.parquet', geometry.assignment())
            write_frame(root/'observations.parquet', pd.DataFrame({'target':fold.target, 't1':t1}))
            if panel is not None:
                write_frame(root/'historical_panel.parquet', panel)
        paths.ensure_dir(root/'atoms')
        for leftover in root.glob('.draft_*'):
            shutil.rmtree(leftover, ignore_errors=True)
        # Scan once so a resumed invocation starts its progress indicator at the
        # real completed count.  The same pass also validates every existing atom
        # before any new model is fitted.
        ready = {name for name in planned if atom_ready(root, name, fp)}
        if atom_progress is not None:
            atom_progress(len(ready), len(planned), "resume" if ready else "")
        def record(name):
            nonlocal computed
            computed += 1
            ready.add(name)
            log(f'complete {name}')
            if atom_progress is not None:
                atom_progress(len(ready), len(planned), name)
            write_json(root/'status.json', {'computed_this_invocation':computed, 'last_error':None})

        for s in geometry.splits:
            if all(atom_id(s.split_id, m, c) in ready for c in cells for m in methods):
                log(f'{s.split_id}: all atoms reused')
                continue
            train = fold.subset(s.train)
            test = fold.subset(s.test, prediction=True)
            todo = [(cell, method) for cell in cells for method in methods
                    if atom_id(s.split_id, method, cell) not in ready]
            if max_atoms is not None:
                todo = todo[:max(max_atoms - computed, 0)]
                if not todo:
                    write_json(root/'status.json', dict(status(root), last_error=None))
                    return root
            # Any atom of a parallel run is computed in a worker, even a lone one.
            # Fitting in the parent would load the model library into the process that
            # later forks, and forking a process that already holds a native thread
            # pool is what breaks worker pools on macOS.
            parallel = workers > 1 and bool(todo) and hasattr(os, 'fork')
            if parallel:
                # Fill the caches every configuration shares, then fork: the workers
                # inherit them and no atom recomputes a split-level result.
                for cell, method in todo:
                    instance = create(method, cfg=cfg, cell=cell)
                    if hasattr(instance, 'prepare'):
                        instance.prepare(train, test)
                lanes = min(workers, len(todo))
                log(f'{s.split_id}: {len(todo)} atoms on {lanes} workers; '
                    f'train_rows={len(train.features)} test_rows={len(test.features)}')
                FORK_CONTEXT.update(cfg=cfg, train=train, test=test, seed=spec['seed'],
                                    root=root, fp=fp, split_id=s.split_id)
                # Methods with their own thread pool size it from the lanes actually
                # running, so a split with few atoms keeps using the whole machine.
                os.environ[LANES_VAR] = str(lanes)
                pool = ProcessPoolExecutor(max_workers=lanes,
                                           mp_context=multiprocessing.get_context('fork'))
                futures = {}
                try:
                    futures = {pool.submit(forked_atom, method, cell):
                               atom_id(s.split_id, method, cell) for cell, method in todo}
                    for future in as_completed(futures):
                        future.result()
                        record(futures[future])
                except BaseException:
                    pool.shutdown(wait=False, cancel_futures=True)
                    raise
                finally:
                    pool.shutdown(wait=True)
                    FORK_CONTEXT.clear()
                    os.environ[LANES_VAR] = '1' 
            else:
                for cell, method in todo:
                    name = atom_id(s.split_id, method, cell)
                    log(f'fit {name}; train_rows={len(train.features)} test_rows={len(test.features)}')
                    compute_atom(cfg, train, test, spec['seed'], root, fp, s.split_id, method, cell)
                    record(name)
            del train, test
        write_json(root/'status.json', dict(status(root), last_error=None))
    except BaseException as exc:
        write_json(root/'status.json', {'last_error':f'{type(exc).__name__}: {exc}', 'computed_this_invocation':computed})
        log(f'BLOCKED: {type(exc).__name__}: {exc}')
        raise
    finally:
        lock.unlink()
    report(root, progress=progress, cell_progress=report_progress)
    return root


def report(root, *, progress=print, cell_progress=None):
    manifest = read_json(root/'run_manifest.json')
    observations = pd.read_parquet(root/'observations.parquet')
    geometry = build_cpcv(observations.index, observations.t1, n=manifest['n'], k=manifest['k'],
                          embargo_bars=manifest['embargo_bars'])
    panel = pd.read_parquet(root/'historical_panel.parquet') if manifest['book_enabled'] else None
    rows, missing = [], []
    total_cells = len(manifest['cells']) * len(manifest['methods'])
    completed_cells = 0
    if cell_progress is not None:
        cell_progress(0, total_cells, "")
    for cell in manifest['cells']:
        for method in manifest['methods']:
            names = [atom_id(s.split_id,method,cell) for s in geometry.splits]
            if not all(atom_ready(root,name,manifest['fingerprint']) for name in names):
                missing.append(f'{cell["config_id"]}/{method}')
                completed_cells += 1
                if cell_progress is not None:
                    cell_progress(completed_cells, total_cells,
                                  f'{cell["config_id"]}/{method} (missing)')
                continue
            scores = {s.split_id:pd.read_parquet(root/'atoms'/name/'scores.parquet')
                      for s,name in zip(geometry.splits,names)}
            for p in range(1,geometry.phi+1):
                path_dir = root/'paths'/cell['config_id']/method/f'P{p:05d}'
                score = assemble_path(geometry,scores,p)
                daily, metrics = evaluate_path(score,observations.target,panel=panel,cfg=manifest['config'])
                write_frame(path_dir/'scores.parquet',score)
                write_frame(path_dir/'daily.parquet',daily)
                rows.append(dict(config_id=cell['config_id'],combiner=method,path=p,**metrics))
            progress(f'paths complete: {cell["config_id"]}/{method}')
            completed_cells += 1
            if cell_progress is not None:
                cell_progress(completed_cells, total_cells,
                              f'{cell["config_id"]}/{method}')
    metrics = pd.DataFrame(rows)
    if not metrics.empty:
        write_frame(root/'path_metrics.parquet',metrics)
        agg = distribution(metrics,['config_id','combiner'])
        paths.atomic_write_text(root/'aggregate_metrics.csv',agg.to_csv(index=False,float_format='%.17g'))
        paired = paired_contrasts(metrics)
        write_frame(root/'paired_contrasts.parquet',paired)
        if not paired.empty:
            paths.atomic_write_text(root/'paired_summary.csv', distribution(paired,['config_id']).to_csv(index=False,float_format='%.17g'))
        paths.atomic_write_text(root/'path_metrics.csv',metrics.to_csv(index=False,float_format='%.17g'))
    checks = {'state':'complete' if not missing else 'partial', 'missing':missing,
              'paths':len(rows), 'expected_paths':len(manifest['cells'])*len(manifest['methods'])*geometry.phi,
              'path_coverage':'PASS' if not missing else 'WARN',
              'library_selection':'WARN: strong preselected on 2023-2024',
              'holdout':'PASS: pre-read parquet metadata gate; only train/val files',
              'book':'PASS' if panel is not None else 'BLOCKED: no historical panel',
              'rankic':'WARN' if not metrics.empty and (metrics.rankic_status=='WARN').any() else 'PASS'}
    write_json(root/'checks_report.json',checks)
    text = '# CPCV report\n\n' + canonical(checks) + '\n'
    text += ('Scenario OOS assessment, not a historically executable walk-forward simulation. '
             'Paths share fitted models and are dependent. Strong=263 was already selected using 2023–2024; '
             'this run does not remove library-selection bias. No winner is selected from the best path.\n\n')
    if not metrics.empty:
        focus = agg.loc[agg.metric.isin(['mean_rankic','sharpe','max_drawdown','pnl'])]
        text += '```csv\n'+focus.to_csv(index=False)+'```\n'
        if not paired.empty:
            text += '\nPaired ic_blend minus equal_rank:\n```csv\n'+distribution(paired,['config_id']).to_csv(index=False)+'```\n'
    paths.atomic_write_text(root/'report.md',text)
    return checks
