"""Model-independent CPCV dates, closed label intervals, purge and embargo.

Inputs: panel index and t1; outputs: deterministic splits and paths.
Contract: AGENT_PLAN.md, CPCV amendment; AFML §12.4 / figures 12.1–12.2.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import comb
import hashlib
from numbers import Integral

import numpy as np
import pandas as pd


def index_hash(index: pd.Index) -> str:
    return hashlib.sha256(pd.util.hash_pandas_object(index, index=False).values.astype('<u8').tobytes()).hexdigest()


@dataclass(frozen=True)
class Split:
    split_id: str
    test_groups: tuple[int, ...]
    train_before: np.ndarray
    train_purged: np.ndarray
    train: np.ndarray
    test: np.ndarray
    paths: tuple[int, ...]


@dataclass(frozen=True)
class CPCV:
    dates: pd.DatetimeIndex
    groups: np.ndarray
    index: pd.MultiIndex
    t1: pd.Series
    splits: tuple[Split, ...]
    n: int
    k: int
    embargo_bars: int

    @property
    def phi(self) -> int:
        return comb(self.n - 1, self.k - 1)

    @property
    def theta(self) -> float:
        return 1 - self.k / self.n

    def assignment(self) -> pd.DataFrame:
        return pd.DataFrame([{'group': g, 'split_id': s.split_id, 'path': p}
                             for s in self.splits for g, p in zip(s.test_groups, s.paths)])

    def split_manifest(self, split: Split) -> dict:
        result = {'split_id': split.split_id, 'test_groups': list(split.test_groups)}
        for name, positions in [('train_before', split.train_before),
                                ('train_purged', split.train_purged),
                                ('train', split.train), ('test', split.test)]:
            idx = self.index[positions]
            dates = pd.DatetimeIndex(idx.get_level_values(0).unique())
            bars = self.dates.get_indexer(dates)
            blocks = np.split(bars, np.flatnonzero(np.diff(bars) != 1) + 1)
            result[name] = {'rows': len(idx), 'dates': len(dates),
                            'index_sha256': index_hash(idx), 'dates_sha256': index_hash(dates),
                            'ranges': [[str(self.dates[b[0]].date()), str(self.dates[b[-1]].date())]
                                       for b in blocks if len(b)]}
        return result


def fixed_intervals(index: pd.MultiIndex, calendar: pd.DatetimeIndex, horizon: int) -> pd.Series:
    """t1 at decision bar + forward shift. Unknown tail endpoints are rejected."""
    if not isinstance(horizon, Integral) or isinstance(horizon, bool) or horizon < 0:
        raise ValueError('horizon must be a nonnegative integer')
    dates = pd.DatetimeIndex(index.get_level_values(0))
    positions = calendar.get_indexer(dates)
    if (positions < 0).any() or (positions + horizon >= len(calendar)).any():
        raise ValueError('unknown label endpoint; trim decision tail before splitting')
    return pd.Series(calendar[positions + horizon], index=index, name='t1')


def overlap_mask(starts: np.ndarray, ends: np.ndarray,
                 test_starts: np.ndarray, test_ends: np.ndarray) -> np.ndarray:
    """Closed interval union; touching endpoints count as intersection."""
    order = np.argsort(test_starts, kind='stable')
    merged = []
    for lo, hi in zip(test_starts[order], test_ends[order]):
        if merged and lo <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    result = np.zeros(len(starts), dtype=bool)
    for lo, hi in merged:
        result |= (starts <= hi) & (ends >= lo)
    return result


def build_cpcv(index: pd.MultiIndex, t1: pd.Series, *, n: int, k: int,
               embargo_bars: int = 0) -> CPCV:
    if not isinstance(index, pd.MultiIndex) or index.nlevels != 2 or index.has_duplicates:
        raise ValueError('unique (date, secid) index required')
    if not index.is_monotonic_increasing:
        raise ValueError('panel must be sorted')
    if not t1.index.equals(index):
        raise ValueError('t1 index differs from panel')
    starts = pd.DatetimeIndex(index.get_level_values(0))
    ends = pd.DatetimeIndex(t1)
    dates = starts.unique()
    if dates.empty or dates.hasnans or ends.hasnans or (ends < starts).any():
        raise ValueError('invalid closed label intervals')
    if (starts >= '2025-01-01').any() or (ends >= '2025-01-01').any():
        raise ValueError('holdout 2025+ forbidden')
    if any(not isinstance(v, Integral) or isinstance(v, bool) for v in (n, k, embargo_bars)):
        raise ValueError("N, k and embargo must be integers")
    if not 1 <= k < n <= len(dates) or embargo_bars < 0:
        raise ValueError('require 1 <= k < N <= T and embargo >= 0')
    size = len(dates) // n
    groups = np.minimum(np.arange(len(dates)) // size, n - 1)
    row_bar = dates.get_indexer(starts)
    row_group = groups[row_bar]
    seen = np.zeros(n, dtype=int)
    splits = []
    for number, test_groups in enumerate(combinations(range(n), k), 1):
        test_mask = np.isin(row_group, test_groups)
        test = np.flatnonzero(test_mask)
        train_before = np.flatnonzero(~test_mask)
        overlap = overlap_mask(starts.asi8, ends.asi8, starts.asi8[test], ends.asi8[test])
        purged = np.flatnonzero(~test_mask & ~overlap)
        embargo = np.zeros(len(index), dtype=bool)
        for group in test_groups:
            last = np.flatnonzero(groups == group)[-1]
            embargo |= (row_bar > last) & (row_bar <= last + embargo_bars)
        train = np.flatnonzero(~test_mask & ~overlap & ~embargo)
        seen[list(test_groups)] += 1
        assigned = tuple(int(seen[g]) for g in test_groups)
        for a in (train_before, purged, train, test):
            a.setflags(write=False)
        splits.append(Split(f'S{number:05d}', test_groups, train_before, purged, train, test, assigned))
    groups.setflags(write=False)
    return CPCV(dates, groups, index, t1.copy(), tuple(splits), n, k, embargo_bars)


def assemble_path(geometry: CPCV, scores: dict[str, pd.DataFrame], path: int) -> pd.DataFrame:
    if not 1 <= path <= geometry.phi:
        raise ValueError('invalid path')
    parts = []
    for split in geometry.splits:
        groups = [g for g, p in zip(split.test_groups, split.paths) if p == path]
        if groups:
            dates = geometry.dates[np.isin(geometry.groups, groups)]
            score = scores[split.split_id]
            parts.append(score.loc[score.index.get_level_values(0).isin(dates)])
    result = pd.concat(parts).sort_index()
    if not result.index.equals(geometry.index):
        raise ValueError('path must cover every panel row exactly once')
    return result
