"""Bounded historical loader: parquet metadata gate before reading values.

Inputs: archived strong wides and train/val panel, never test files.
Outputs: FoldData, label endpoints and input hashes. Contract: AGENT_PLAN.md CPCV.
"""
from __future__ import annotations

import json
import os
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from . import paths, data
from .cpcv_methods import FoldData
from .cpcv_split import fixed_intervals


def read_historical(path, *, date_column='begin', start=None):
    """Refuse any row group possibly containing holdout before value I/O.

    A mixed pre/post-2025 row group is refused, not read and filtered afterwards.
    """
    path = paths.guard_read(path)
    parquet = pq.ParquetFile(path)
    names = parquet.schema_arrow.names
    if date_column not in names:
        raise ValueError(f'{path}: explicit date column required')
    column = names.index(date_column)
    for group in range(parquet.metadata.num_row_groups):
        stats = parquet.metadata.row_group(group).column(column).statistics
        if stats is None or not stats.has_min_max or stats.null_count:
            raise ValueError(f'{path}: date bounds cannot be proven before read')
        if pd.Timestamp(stats.max) >= pd.Timestamp('2025-01-01'):
            raise ValueError(f'{path}: holdout 2025+ row group refused before read')
    filters = [(date_column, '<', pd.Timestamp('2025-01-01'))]
    if start is not None:
        filters.append((date_column, '>=', pd.Timestamp(start)))
    frame = pd.read_parquet(path, filters=filters)
    return frame


def load_history(cfg, *, progress=print, wide_progress=None):
    spec = cfg['cpcv']
    constants = json.loads(paths.repo_input(cfg['inputs']['library_run_meta']).read_text())['constants']
    for key, value in constants.items():
        if key.startswith('ALPHA_'):
            os.environ[key] = str(value)
    os.environ['ALPHA_PANEL_DIR'] = str(paths.repo_input(cfg['inputs']['panel_dir']))
    os.environ['ALPHA_PARTITION'] = 'train_val'
    from foundation.market_series import ic_target
    # Read only the named physically bounded historical partitions, including
    # historical warmup for the canonical causal target, never a test partition.
    panel_files = [paths.repo_input(cfg['inputs']['panel_dir']) / f'{p}.parquet' for p in ('train', 'val')]
    panel = pd.concat([read_historical(p) for p in panel_files]).sort_index()
    if panel.index.has_duplicates:
        raise ValueError('panel dates/secids duplicate across partitions')
    report_file = paths.repo_input(cfg['inputs']['strong_universe_report'])
    fids = tuple(sorted(json.loads(report_file.read_text())['admitted']))
    if len(fids) != 263 or len(set(fids)) != 263:
        raise ValueError('strong universe must contain 263 unique factors')
    checksum_file = paths.repo_input(cfg['inputs']['wides_checksums'])
    checksums = json.loads(checksum_file.read_text())
    if not set(fids) < set(checksums) or len(checksums) != 347:
        raise ValueError('strong must be subset of base 347')
    directory = paths.repo_input(cfg['inputs']['strong_universe_dir'])
    if set(fids) != {p.name for p in directory.iterdir() if p.is_dir() and len(p.name) == 8}:
        raise ValueError('strong report/directory mismatch')
    hashes = {str(p.relative_to(paths.REPO_ROOT)): data.sha256_file(p) for p in panel_files}
    for p in (report_file, checksum_file, paths.repo_input(cfg['inputs']['library_run_meta'])):
        hashes[paths.rel(p)] = data.sha256_file(p)
    wides = {}
    canonical = None
    if wide_progress is not None:
        wide_progress(0, len(fids), "")
    for i, fid in enumerate(fids, 1):
        p = paths.repo_input(cfg['inputs']['wides_dir']) / f'{fid}.parquet'
        wide = read_historical(p, start=spec['start'])
        digest = data.sha256_file(p)
        if digest != checksums[fid]:
            raise ValueError(f'wide checksum mismatch: {fid}')
        hashes[paths.rel(p)] = digest
        wide.index = pd.DatetimeIndex(wide.index, name='begin')
        wide.columns.name = 'secid'
        wide = wide.sort_index(axis=1)
        if canonical is None:
            canonical = wide
        if not wide.index.equals(canonical.index) or not wide.columns.equals(canonical.columns):
            raise ValueError('factor axes differ')
        if np.isinf(wide.to_numpy()).any():
            raise ValueError(f'nonfinite raw factor {fid}: infinity')
        wides[fid] = wide
        if wide_progress is not None:
            wide_progress(i, len(fids), fid)
        if i % 50 == 0 or i == len(fids):
            progress(f'historical wides {i}/{len(fids)}')
    calendar = canonical.index
    panel_calendar = panel.index.get_level_values('begin').unique().sort_values()
    if not calendar.equals(panel_calendar[panel_calendar >= spec['start']]):
        raise ValueError('panel and wide trading calendars differ')
    horizon = spec['label_horizon_bars']
    y = ic_target(panel['ret'].unstack('secid'), panel,
                  beta_window_bars=cfg['book']['beta_window_bars'], mode=spec['target_mode']).shift(-horizon)
    dates = calendar[:-horizon] if horizon else calendar
    features = pd.concat({fid: wide.loc[dates].stack(future_stack=True)
                          for fid, wide in wides.items()}, axis=1).sort_index()
    target = y.reindex(index=dates, columns=canonical.columns).stack(future_stack=True).reindex(features.index)
    endpoints = fixed_intervals(features.index, calendar, horizon)
    hashes['target_values_sha256'] = __import__('hashlib').sha256(
        pd.util.hash_pandas_object(target).values.tobytes()).hexdigest()
    return FoldData(features, target), endpoints, hashes, panel
