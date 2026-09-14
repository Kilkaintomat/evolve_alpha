"""Conditional robustness diagnostics of fixed portfolios, with no feedback to selection."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
import itertools
from pathlib import Path
import time

import numpy as np
import pandas as pd

from audit_hourly_factors import read, save, init_worker


def stationary_indices(n, draws, mean_block, rng):
    """Politis-Romano stationary bootstrap: geometric blocks on a circular series."""
    indices = np.empty((draws, n), dtype=np.int32)
    indices[:, 0] = rng.integers(n, size=draws)
    for t in range(1, n):
        restart = rng.random(draws) < 1/mean_block
        indices[:, t] = np.where(restart, rng.integers(n, size=draws), (indices[:, t-1]+1) % n)
    return indices


def bootstrap_sessions(net, replicas=2000, seed=20260914):
    daily = (1+net).groupby(net.index.normalize()).prod()-1
    x = daily.to_numpy()
    result = dict(n_sessions=len(x), daily_sharpe=float(x.mean()/x.std(ddof=1)*np.sqrt(252)) if x.std(ddof=1)>1e-12 else 0.)
    result['blocks'] = []
    for length in (5, 20, 60):
        rng = np.random.default_rng(seed+length)
        indices = stationary_indices(len(x), replicas, length, rng)
        values = x[indices]
        means = values.mean(axis=1)
        std = values.std(axis=1, ddof=1)
        sharpes = np.divide(means, std, out=np.zeros_like(means), where=std>1e-12)*np.sqrt(252)
        # Center the observed series for a one-sided test of zero daily mean.
        null_mean = means-x.mean()
        p = (1+int((null_mean>=x.mean()).sum()))/(replicas+1)
        result['blocks'].append(dict(mean_block_sessions=length,
            annual_mean_return_ci95=np.quantile(means*252, [.025, .975]).tolist(),
            daily_sharpe_ci95=np.quantile(sharpes, [.025, .975]).tolist(),
            one_sided_centered_mean_p=float(p)))
    result['interpretation'] = 'Conditional on the already selected portfolio; no correction for the adaptive factor search or past inspection of this test.'
    return result


def signal_redundancy(matrix):
    """Covariance contribution is a signal diagnostic, not portfolio PnL attribution."""
    values = np.nan_to_num(matrix, nan=0.)
    covariance = np.atleast_2d(np.cov(values, rowvar=False))
    sd = np.sqrt(np.maximum(np.diag(covariance), 0))
    denom = np.outer(sd, sd)
    corr = np.divide(covariance, denom, out=np.zeros_like(covariance), where=denom>1e-16)
    eigen = np.linalg.eigvalsh(corr)
    effective = float(eigen.sum()**2/np.square(eigen).sum()) if np.square(eigen).sum()>0 else 0.
    total = float(covariance.sum())
    shares = covariance.sum(axis=1)/total if total>1e-16 else np.zeros(len(sd))
    return dict(correlation=corr.tolist(), effective_factors=effective,
                first_pc_fraction=float(eigen[-1]/eigen.sum()) if eigen.sum()>0 else 0.,
                signal_variance_shares=shares.tolist())


def metrics_slices(net):
    from factor_portfolio.prepared_b1 import metric_card
    spans = {'full_2014_2024': ('2014-01-01', '2025-01-01'),
             'development_2014_2021': ('2014-01-01', '2022-01-01'),
             'reserved_2022': ('2022-01-01', '2023-01-01'),
             'reporting_2023_2024': ('2023-01-01', '2025-01-01')}
    return {name: metric_card(net.loc[(net.index>=start)&(net.index<end)], annual_bars=2458)
            for name, (start, end) in spans.items()}


def arm_task(name, arm):
    import audit_hourly_factors as context
    from factor_portfolio.prepared_b1 import simulate_prepared
    from factor_portfolio.prepared_b2 import simulate_prepared_b2
    b = context.DATA.book
    output = context.OUT/'arms'/name
    output.mkdir(parents=True, exist_ok=True)
    began = time.monotonic()
    rows = [read(context.OUT/'full_rows'/f'{key}.json') if (context.OUT/'full_rows'/f'{key}.json').exists()
            else dict(status='error', error='No full-history factor') for key in arm['keys']]
    missing = [dict(sha256=k, error=r.get('error')) for k,r in zip(arm['keys'],rows) if r['status']!='computed']
    keys = [k for k,r in zip(arm['keys'],rows) if r['status']=='computed']
    if missing and not arm.get('partial_allowed'):
        result = dict(status='unavailable', intended=len(arm['keys']), missing=missing)
        save(output/'result.json', result)
        return name, result
    if not keys:
        result = dict(status='unavailable', intended=len(arm['keys']), missing=missing)
        save(output/'result.json', result)
        return name, result
    full_ix = np.flatnonzero((b.dates>='2014-01-01')&(b.dates<'2025-01-01'))
    train_sample = np.flatnonzero((b.dates>='2014-01-01')&(b.dates<'2022-01-01'))[::20]
    ranks = []
    summary_matrix = []
    sum_rank = np.zeros(b.universe.shape)
    sum_centered = np.zeros_like(sum_rank)
    any_seen = np.zeros(b.universe.shape, bool)
    observed_count = np.zeros(b.universe.shape, np.int32)
    for key in keys:
        raw = pd.read_parquet(context.OUT/'full_factors'/f'{key}.parquet')*arm['signs'][key]
        rank = raw.rank(axis=1, pct=True).to_numpy()
        observed = np.isfinite(rank)
        any_seen |= observed
        observed_count += observed
        sum_rank += np.nan_to_num(rank, nan=0.)
        centered = np.where(observed, rank-.5, 0.)
        sum_centered += centered
        if not arm.get('control'):
            ranks.append(centered)
            summary_matrix.append(centered[train_sample].ravel())
    def frame(values):
        values = values.copy()
        values[~b.universe] = np.nan
        values[~any_seen.any(axis=1)] = np.nan
        return pd.DataFrame(values, index=b.dates, columns=b.names)
    centered_blend = frame(sum_centered/len(keys))
    legacy_values = sum_rank/len(keys)
    legacy_values[~any_seen] = np.nan
    legacy_blend = frame(legacy_values)
    params = arm['manifest'].get('execution', dict(top_k=3,n_drop=2,rebalance_every=10,fee=.0003,rank_buffer=0))
    def simulate(factor, fee=.0003, liquidate=False, indices=None, trace=False):
        segments = [('account', full_ix if indices is None else indices)]
        if arm['book']=='b1':
            return simulate_prepared(b, factor, segments, fee=fee, liquidate=liquidate, trace=trace)
        cfg = {**params, 'fee':fee, 'annual_bars':2458}
        return simulate_prepared_b2(context.DATA, factor, segments, **cfg, liquidate=liquidate, trace=trace)
    use_legacy = arm.get('historical_blend')=='uncentered'
    primary_blend = legacy_blend if use_legacy else centered_blend
    primary = simulate(primary_blend, trace=True)
    corrected = simulate(centered_blend)
    net = primary['net']
    cards = metrics_slices(net)
    pd.DataFrame(dict(net=net,equity=primary['equity'],centered_net=corrected['net'],
                     fees=primary['fee_returns'],turnover=primary['turnover'])).to_csv(output/'curves.csv')
    test_ix = np.flatnonzero((b.dates>='2023-01-01')&(b.dates<'2025-01-01'))
    terminal = simulate(primary_blend, indices=test_ix, liquidate=True, trace=True)
    save(output/'terminal_positions.json', terminal['terminal_states'])
    # An exact ledger check covers every executed trade, not a sample.
    errors = []
    for position, equity in zip(primary['positions'], primary['equity']):
        errors.append(abs(position['cash']+sum(position['holdings'].values())-equity))
    fills_unavailable = sum(not b.tradeable[b.dates.get_loc(t['time']), b.names.get_loc(t['symbol'])]
                            for t in primary['trades'])
    result = dict(status='partial' if missing else 'computed', intended=len(arm['keys']),
                  actual=len(keys), keys=keys, missing=missing, book=arm['book'],
                  blend=arm.get('historical_blend','centered'), selection=arm.get('selection'),
                  metrics=cards, centered_metrics=metrics_slices(corrected['net']),
                  standalone_test_with_exit=terminal['metrics'], terminal_states=terminal['terminal_states'],
                  trades=len(primary['trades']), max_ledger_error=max(errors, default=0.),
                  unavailable_fills=fills_unavailable)
    result['annual'] = {str(year):metrics_slices_for_year(net, year) for year in range(2014,2025)}
    result['cost_stress'] = {}
    for fee in (.0003,.0006,.001):
        r = primary if fee==.0003 else simulate(primary_blend, fee=fee)
        result['cost_stress'][str(fee)] = metrics_slices(r['net'])
    test_net = net.loc[(net.index>='2023-01-01')&(net.index<'2025-01-01')]
    result['bootstrap'] = bootstrap_sessions(test_net, context.INPUT['bootstrap_replicates'])
    if not arm.get('control'):
        # Cache dimensions are fixed by the frozen membership. No re-ranking by
        # any reporting performance occurs here or in the report builder.
        result['signal_redundancy'] = signal_redundancy(np.array(summary_matrix).T)
        individual = pd.DataFrame(index=net.index)
        loo = []
        for j, key in enumerate(keys):
            single = simulate(frame(ranks[j]))
            individual[key[:12]] = single['net']
            # LOO uses exactly the same missing-value convention as the primary.
            if len(keys)>1:
                if use_legacy:
                    raw = pd.read_parquet(context.OUT/'full_factors'/f'{key}.parquet')*arm['signs'][key]
                    contribution = raw.rank(axis=1,pct=True).fillna(0.).to_numpy()
                    without_values = (sum_rank-contribution)/(len(keys)-1)
                    remaining = observed_count-raw.notna().to_numpy()
                    without_values[remaining==0] = np.nan
                    without = frame(without_values)
                else:
                    raw = pd.read_parquet(context.OUT/'full_factors'/f'{key}.parquet')
                    remaining = observed_count-raw.notna().to_numpy()
                    without_values = (sum_centered-ranks[j])/(len(keys)-1)
                    without_values[~remaining.any(axis=1)] = np.nan
                    without = frame(without_values)
                excluded = simulate(without)
                loo.append(dict(sha256=key, individual=metrics_slices(single['net']),
                                without=metrics_slices(excluded['net']),
                                test_pnl_change=metrics_slices(excluded['net'])['reporting_2023_2024']['net_pnl']-
                                                cards['reporting_2023_2024']['net_pnl']))
            print('attribution',name,j+1,len(keys),flush=True)
        individual.to_csv(output/'individual_returns.csv')
        result['leave_one_out'] = loo
    result['seconds'] = time.monotonic()-began
    save(output/'result.json', result)
    return name, result


def metrics_slices_for_year(net, year):
    from factor_portfolio.prepared_b1 import metric_card
    return metric_card(net.loc[net.index.year==year], annual_bars=2458)


def analyze(input_path, output):
    protocol = read(input_path)
    frozen = read(Path(output)/'controls_frozen.json')
    arms = dict(protocol['scenarios'])
    for label, control in frozen['controls'].items():
        book, horizon = label.split('_')
        template = protocol['scenarios']['exp39' if horizon=='2' else 'exp36_epoch25']
        for mode, keys in [('seed_top32',control['top32']),('seed_pool',protocol['seed_keys'])]:
            arms[f'{label}_{mode}'] = dict(book=book, manifest=template['manifest'], keys=keys,
                signs=control['signs'], selection='TRAIN Top32' if mode=='seed_top32' else 'all original formulas',
                historical_blend='centered', control=True, partial_allowed=mode=='seed_pool')
    save(Path(output)/'attribution_plan.json', dict(arms=arms, fixed_before_attribution=True,
         test_ranking_used=False, conditional_bootstrap=True))
    completed = {}
    with ProcessPoolExecutor(max_workers=min(8,len(arms)),mp_context=get_context('spawn'),
            initializer=init_worker,initargs=(str(input_path),str(output),'test')) as pool:
        pending = {}
        for name, arm in arms.items():
            path=Path(output)/'arms'/name/'result.json'
            if path.exists():completed[name]=read(path)
            else:pending[pool.submit(arm_task,name,arm)]=name
        for future in as_completed(pending):
            name,result=future.result();completed[name]=result
            save(Path(output)/'attribution_progress.json',dict(done=len(completed),total=len(arms),last=name))
    save(Path(output)/'comparison.json',completed)
    print('ATTRIBUTION_FINISHED',len(completed),flush=True)
