"""Frozen reporting rules for TRAIN blocks; never feeds evolution or chooses an epoch."""
from __future__ import annotations

import hashlib
import signal
from contextlib import contextmanager

import numpy as np
import pandas as pd

from foundation.portfolio_evaluation import simulate_evaluation
from factor_research.ic_metrics import ic_series
from foundation.development_protocol import block_indices, required_block_means


@contextmanager
def evaluation_timeout(seconds=120):
    def expired(signum, frame):
        raise TimeoutError(f'Candidate exceeded {seconds}s')
    previous = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def evaluate_code(code, panel, *, timeout_seconds=120):
    with evaluation_timeout(timeout_seconds):
        scope = {'__name__': 'report_candidate'}
        exec(compile(code, '<report_candidate>', 'exec'), scope)
        value = scope['entrypoint'](panel.copy(deep=True))
        if isinstance(value, pd.Series):
            value = value.unstack('secid')
        if not isinstance(value, pd.DataFrame):
            raise TypeError('Candidate did not return a factor matrix')
        return value.replace([np.inf, -np.inf], np.nan)


def select_train_candidates(snapshot, top_n=16):
    programs = [p for p in snapshot['programs']
                if p['metrics'].get('is_valid', 0) > 0
                and np.isfinite(p['metrics'].get('fitness', np.nan))]
    programs.sort(key=lambda p: (-p['metrics']['fitness'], p['id']))
    selected, seen = [], set()
    for program in programs:
        sha = hashlib.sha256(program['code'].encode()).hexdigest()
        if sha in seen:
            continue
        seen.add(sha)
        selected.append(program)
        if len(selected) >= top_n:
            break
    return selected


def role_quality(factor, book, target, manifest, role):
    factor = factor.reindex(index=book.dates, columns=book.names).where(book.universe)
    ic = ic_series(factor, target, method='spearman').reindex(book.dates)
    coverage = factor.notna().sum(axis=1).to_numpy() / np.maximum(book.universe.sum(axis=1), 1)
    segments = block_indices(book.dates, manifest, role)
    means = required_block_means(ic, coverage, book.dates, manifest, role, segments=segments)
    result = {
        'rank_ic': float(means.mean()), 'block_ic': means.tolist(),
        'block_ids': [name for name, _ in segments],
        'positive_ic_blocks': int((means > 0).sum()),
    }
    try:
        sim = simulate_evaluation(book, factor, segments, liquidate=True)
        result.update(block_pnl=[row['net_pnl'] for row in sim['blocks']], **sim['metrics'])
    except ValueError as exc:
        result['simulation_error'] = str(exc)
    return result


def quality_ratios(inside, outside):
    # Cumulative PnL is not comparable for windows with different durations.
    def ratio(metric):
        a, b = inside.get(metric), outside.get(metric)
        if a is None or b is None or not np.isfinite(a) or not np.isfinite(b) or a <= 1e-10:
            return None
        return float(b / a)
    return {metric: ratio(metric)
            for metric in ('rank_ic', 'sharpe', 'sharpe_excess_ruonia', 'cagr')}


def equal_rank_blend(factors):
    blend = None
    for factor in factors:
        ranks = factor.rank(axis=1, pct=True)
        blend = ranks if blend is None else blend.add(ranks, fill_value=0)
    return None if blend is None else blend / len(factors)


def signal_component(factor):
    """Center and scale each causal cross-section; no cross-sectional ranks.

    Common mean absolute scale keeps alpha units comparable. Missing/constant
    components contribute zero with a fixed denominator, not a larger weight
    for the remaining alphas.
    """
    f=factor.replace([np.inf,-np.inf],np.nan)
    # Two common scales avoid overflow without changing relative deviations.
    f=f.div(f.abs().max(axis=1).replace(0.,np.nan),axis=0)
    centered=f.sub(f.mean(axis=1),axis=0)
    return centered.div(centered.abs().mean(axis=1).replace(0.,np.nan),axis=0).fillna(0.)


def blend_component(factor, mode):
    if mode=="signal":return signal_component(factor)
    if mode=="rank":return factor.rank(axis=1,pct=True)
    raise ValueError("Unknown ensemble blend mode")


def configured_blend_mode():
    import os
    if os.environ.get("ALPHA_ROBUST_PROTOCOL")=="1":
        from foundation.development_protocol import load_manifest
        return load_manifest().get("ensemble_blend","rank")
    return "rank"


def ensemble_blend(factors, mode=None):
    mode=configured_blend_mode() if mode is None else mode
    blend=None
    for factor in factors:
        part=blend_component(factor,mode)
        blend=part if blend is None else blend.add(part,fill_value=0)
    return None if blend is None else blend/len(factors)


def plateau_diagnostic(reports):
    valid = [r for r in reports if r.get('ensemble')]
    if len(valid) < 3:
        return {'status': 'insufficient_checkpoints', 'stops_evolution': False}
    # Paired quarter differences retain regime heterogeneity; these overlapping
    # reporting looks are descriptive, not independent hypothesis tests.
    last = valid[-3:]
    pairs = []
    rng = np.random.default_rng(20260910)
    for prev, cur in zip(last, last[1:]):
        diff = np.array(cur['ensemble']['admission']['block_ic']) - np.array(prev['ensemble']['admission']['block_ic'])
        boot = rng.choice(diff, size=(4000, len(diff)), replace=True).mean(axis=1)
        pairs.append({'from_epoch': prev['epoch'], 'to_epoch': cur['epoch'],
                      'ic_change': float(diff.mean()),
                      'descriptive_quarter_bootstrap_95': np.quantile(boot, [.025, .975]).tolist()})
    small = all(abs(p['ic_change']) < .002 for p in pairs)
    return {'status': 'possible_plateau' if small else 'quality_still_changing',
            'threshold_absolute_rank_ic': .002, 'comparisons': pairs,
            'stops_evolution': False, 'selects_epoch': False}
