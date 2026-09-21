"""Path daily OOS RankIC, B2 adapter and distributions (never model selection).

Inputs: complete OOS paths. Outputs: daily series and paired summaries.
Contract: AGENT_PLAN.md CPCV; public B2 simulator receives historical panel only.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from .s7_rankic import daily_rankic

METRICS = ('mean_rankic', 'rankic_ir', 'pos_rankic_days', 'sharpe', 'cumulative_return',
           'annualized_return', 'max_drawdown', 'calmar', 'pnl', 'n_days', 'n_observations', 'coverage')


def book_series(scores, panel, cfg):
    if panel is None:
        return None, 'BLOCKED: no historical panel supplied for B2'
    dates = pd.DatetimeIndex(panel.index.get_level_values('begin'))
    if (dates >= '2025-01-01').any():
        raise ValueError('holdout forbidden in B2 adapter')
    from factor_portfolio.beta_neutral import simulate_beta_neutral
    result = simulate_beta_neutral(scores, panel, sim_start=scores.index.min(),
                                   sim_stop=scores.index.max(), top_k=cfg['book']['top_k'],
                                   n_drop=cfg['book']['n_drop'], fee=cfg['book']['fee_per_side'])
    if not result.net.index.equals(scores.index) or not np.isfinite(result.net).all():
        raise ValueError('B2 path daily axis or values invalid')
    return result.net, ''


def evaluate_path(score, target, *, panel=None, cfg=None):
    wide, y = score.score.unstack('secid'), target.unstack('secid')
    daily = daily_rankic(wide, y, wide.index).drop(columns='config_id').set_index('begin')
    ic = daily.rankic.dropna()
    sd = float(ic.std(ddof=1))
    metrics = {'mean_rankic': float(ic.mean()), 'rankic_ir': float(ic.mean()/sd) if sd > 0 else None,
               'pos_rankic_days': float((ic > 0).mean()), 'n_days': len(wide),
               'n_valid_rankic_days': len(ic), 'n_observations': int(daily.n_names.sum()),
               'coverage': float(len(ic) / len(wide)), 'score_coverage': 1.0}
    net, reason = book_series(wide, panel, cfg)
    metrics['book_status'] = 'BLOCKED' if reason else 'PASS'
    metrics['book_reason'] = reason
    metrics['rankic_status'] = 'PASS' if len(ic) == len(wide) else 'WARN'
    if net is None:
        for key in METRICS[3:9]:
            metrics[key] = None
    else:
        from foundation.annualization import ANNUAL_BARS
        eq = (1 + net).cumprod()
        # Include initial capital=1 in peaks: an initial loss is a drawdown.
        peak = eq.cummax().clip(lower=1.0)
        dd = 1 - eq / peak
        ann = float(eq.iloc[-1] ** (ANNUAL_BARS / len(net)) - 1) if eq.iloc[-1] > 0 else None
        vol = float(net.std(ddof=1))
        metrics.update(sharpe=float(net.mean()/vol*np.sqrt(ANNUAL_BARS)) if vol > 1e-12 else None,
                       cumulative_return=float(eq.iloc[-1]-1), annualized_return=ann,
                       max_drawdown=float(dd.max()), calmar=ann/float(dd.max()) if ann is not None and dd.max()>0 else None,
                       pnl=float(eq.iloc[-1]-1), pnl_units='fraction of initial capital (compounded net B2)')
        daily = daily.assign(net=net, equity=eq, drawdown=dd)
    return daily, metrics


def distribution(frame, keys):
    rows = []
    for identity, part in frame.groupby(keys, sort=True, dropna=False):
        if not isinstance(identity, tuple):
            identity = (identity,)
        base = dict(zip(keys, identity))
        for metric in METRICS:
            values = pd.to_numeric(part[metric], errors='coerce').dropna()
            row = dict(base, metric=metric, n_paths=len(part), n_valid=len(values))
            row.update({name: None for name in ('mean','median','std','min','p10','p25','p75','p90','max')})
            if len(values):
                row.update(mean=values.mean(), median=values.median(), std=values.std(ddof=1),
                           min=values.min(), p10=values.quantile(.1), p25=values.quantile(.25),
                           p75=values.quantile(.75), p90=values.quantile(.9), max=values.max())
            rows.append(row)
    return pd.DataFrame(rows)


def paired_contrasts(metrics):
    left = metrics.loc[metrics.combiner == 'equal_rank'].set_index(['config_id','path'])
    right = metrics.loc[metrics.combiner == 'ic_blend'].set_index(['config_id','path'])
    shared = left.index.intersection(right.index)
    return (right.loc[shared, list(METRICS)].apply(pd.to_numeric, errors='coerce') -
            left.loc[shared, list(METRICS)].apply(pd.to_numeric, errors='coerce')).reset_index()
