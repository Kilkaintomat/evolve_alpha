"""Train-only clustering and two combiners over a shared partition interface.

Inputs: train FoldData plus frozen configuration. Outputs: JSON fitted state, scores.
Contract: AGENT_PLAN.md CPCV; S7 equal-rank formula and Combiner ICIR/L1 formula.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import importlib
import numpy as np
import pandas as pd
from factor_research.ic_metrics import ic_series
from factor_portfolio.combiner import ic_weighted_blend

from .cpcv_methods import FoldData, register
from .data import xs_zscore
from .s7_composite import prepare_centered_ranks, build_composite, build_output_features
from .s7_representatives import build_cluster_membership

ALGORITHMS = ('average', 'spectral', 'kmeans', 'gmm')


def digest_array(values):
    return hashlib.sha256(np.ascontiguousarray(values, dtype='<f8').tobytes()).hexdigest()


def wide_features(fold):
    """Unstack once per fold: every configuration of a split reuses the same wides.

    The result is read-only for all callers (blends and composites build new frames),
    so caching it costs one dictionary and removes 72 rebuilds per test fold.
    """
    cached = fold.cache.get('wides')
    if cached is None:
        cached = {str(fid): fold.features[fid].unstack('secid') for fid in fold.features.columns}
        fold.cache['wides'] = cached
    return cached


def prepare_train(train: FoldData):
    """All fitted statistics see only the already-purged training rows."""
    if 'cluster_train' in train.cache:
        return train.cache['cluster_train']
    if train.target is None or train.features.empty:
        raise ValueError('nonempty train targets required')
    wides = wide_features(train)
    y = train.target.unstack('secid')
    stats = []
    normalized = []
    for fid, wide in wides.items():
        daily = ic_series(wide, y, method='spearman')
        sd = float(daily.std(ddof=1))
        icir = float(daily.mean() / sd) if len(daily) > 1 and sd > 1e-12 else 0.0
        sign = 1.0 if not np.isfinite(icir) or icir >= 0 else -1.0
        stats.append({'fid': fid, 'abs_icir': abs(icir) if np.isfinite(icir) else 0.0,
                      'sign_fit': sign, 'mean_ic': float(daily.mean()), 'n_ic': len(daily)})
        normalized.append(xs_zscore(wide).to_numpy().ravel())
    corr = np.corrcoef(np.stack(normalized)).astype(np.float64)
    if not np.isfinite(corr).all():
        raise ValueError('train factor geometry nonfinite (constant factor)')
    d_abs = 1 - np.abs(corr)
    np.fill_diagonal(d_abs, 0.)
    k_abs = corr ** 2
    vals, vecs = np.linalg.eigh(k_abs)
    order = np.argsort(vals, kind='stable')[::-1]
    vals, vecs = vals[order], vecs[:, order]
    keep = vals > len(vals) * np.finfo(float).eps * vals.max()
    emb = (vecs[:, keep] * np.sqrt(vals[keep])).astype(np.float64)
    result = {'wides': wides, 'stats': pd.DataFrame(stats), 'd_abs': d_abs,
              'k_abs': k_abs, 'E': emb, 'geometry_sha256': digest_array(corr),
              'spectrum': vals.tolist()}
    train.cache['cluster_train'] = result
    return result


def fitted_partition(train, cfg, cell):
    key = ('partition', cell['algorithm'], cell['k'])
    if key in train.cache:
        return train.cache[key]
    prepared = prepare_train(train)
    name, k = cell['algorithm'], int(cell['k'])
    if name not in ALGORITHMS:
        raise ValueError(f'algorithm disabled: {name}')
    module = importlib.import_module(f'clasters.{name}')
    # Modules own the frozen multi-start parameters. Validate config parity first.
    spec = cfg['methods'][name]
    result = module.fit_partition(prepared[spec['input']], k, fids=list(train.features.columns))
    if result.is_blocked:
        raise ValueError(f'partition BLOCKED {name} K={k}: {result.na_reason}')
    membership = build_cluster_membership(result.labels_canonical, result.fids,
                                           prepared['d_abs'], prepared['stats'],
                                           algorithm=name, k=k)
    diag = {'algorithm': name, 'k': k, 'geometry_sha256': prepared['geometry_sha256'],
            'spectrum': prepared['spectrum'], 'labels': result.labels_canonical.tolist(),
            'canonical_seed': result.canonical_run.seed,
            'runs': [{'seed': r.seed, 'labels': r.labels.tolist(), 'objective': r.objective,
                      'converged': r.converged, 'diagnostics': dict(r.diagnostics)} for r in result.runs]}
    train.cache[key] = membership, diag
    return membership, diag


def blend_inputs(wides, membership, representative):
    """Real reps use original oriented values; cluster_mean is the S7 synthetic feature.

    IC blend subsequently uses its own canonical winsorized XS z-score.
    """
    if representative == 'cluster_mean':
        outputs = build_output_features(prepare_centered_ranks(wides), membership, representative)
    else:
        flag = {'medoid': 'is_medoid', 'best_fit': 'is_best_fit'}[representative]
        chosen = membership.loc[membership[flag]].sort_values('cluster_id')
        outputs = tuple(wides[row.fid] * row.sign_fit for row in chosen.itertuples())
    return pd.concat({f'cluster_{i:03d}': out.stack(future_stack=True)
                      for i, out in enumerate(outputs)}, axis=1).fillna(0.0)


@dataclass
class FittedRank:
    membership: pd.DataFrame
    representative: str
    state: dict

    def predict(self, test):
        score = build_composite(prepare_centered_ranks(wide_features(test)),
                                self.membership, self.representative)
        return score.stack(future_stack=True).reindex(test.features.index).to_frame('score')

    def diagnostics(self):
        return self.state


@dataclass
class FittedBlend:
    membership: pd.DataFrame
    representative: str
    weights: dict
    state: dict

    def predict(self, test):
        x = blend_inputs(wide_features(test), self.membership, self.representative)
        score = ic_weighted_blend(x, self.weights)
        return score.reindex(test.features.index).to_frame('score').astype(np.float64)

    def diagnostics(self):
        return self.state


class ClusterMethod:
    def __init__(self, *, cfg, cell):
        self.cfg, self.cell = cfg, cell

    def prepare(self, train, test):
        """Precompute everything all cells of this split share.

        The runner calls this before it forks parallel workers, so the geometry,
        the canonical partition and the unstacked test factors are computed once
        and inherited, instead of once per worker.
        """
        fitted_partition(train, self.cfg, self.cell)
        wide_features(test)

    def common(self, train, seed):
        membership, diag = fitted_partition(train, self.cfg, self.cell)
        state = dict(diag, seed=int(seed), representative=self.cell['representative'],
                     membership=membership.drop(columns=['membership_prob']).to_dict('records'),
                     train_index_sha256=hashlib.sha256(
                         pd.util.hash_pandas_object(train.features.index).values.tobytes()).hexdigest())
        return membership.copy(), state


class EqualRank(ClusterMethod):
    name = 'equal_rank'

    def fit(self, train: FoldData, *, seed: int):
        membership, state = self.common(train, seed)
        state.update(method=self.name, weights=[1 / self.cell['k']] * self.cell['k'])
        return FittedRank(membership, self.cell['representative'], state)


class ICBlend(ClusterMethod):
    name = 'ic_blend'

    def fit(self, train: FoldData, *, seed: int):
        membership, state = self.common(train, seed)
        x = blend_inputs(prepare_train(train)['wides'], membership, self.cell['representative'])
        # Match Combiner.fit: aligned inputs and missing target become zero.
        y = train.target.reindex(x.index).fillna(0.0).unstack('secid')
        raw, invalid = {}, []
        for col in x:
            daily = ic_series(x[col].unstack('secid'), y, method='spearman')
            sd = float(daily.std(ddof=1)) if len(daily) > 1 else 1.0
            weight = float(daily.mean() / sd) if sd > 1e-12 else 0.0
            if not np.isfinite(weight):
                invalid.append(col)
                weight = 0.0
            raw[col] = weight
        total = sum(abs(v) for v in raw.values())
        weights = {key: val / total if total >= 1e-12 else 0.0 for key, val in raw.items()}
        state.update(method=self.name, raw_icir=raw, weights=weights,
                     zero_weights=total < 1e-12, invalid_weights=invalid,
                     weight_normalization='sum_abs=1; all-zero -> neutral scores',
                     missing_target='zero (Combiner.fit contract)')
        return FittedBlend(membership, self.cell['representative'], weights, state)


def register_builtins():
    from .cpcv_methods import REGISTRY
    for cls in (EqualRank, ICBlend):
        if cls.name not in REGISTRY:
            register(cls.name, cls, version='1')
