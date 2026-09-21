"""S7 centred-rank features, equal-cluster composites and stable score hashes."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd

from .s7_representatives import REPRESENTATIVES, S7RepresentativeError


class S7CompositeError(RuntimeError):
    """Feature axes, membership or score output violates the S7 contract."""


def centered_pct_rank(wide: pd.DataFrame) -> pd.DataFrame:
    """Exact exp33 feature transform: row-wise pct-rank followed by centring."""
    if not isinstance(wide, pd.DataFrame):
        raise S7CompositeError("factor wide must be a pandas DataFrame")
    ranked = wide.rank(axis=1, pct=True)
    out = ranked.sub(ranked.mean(axis=1), axis=0)
    return out.astype(np.float64, copy=False)


def prepare_centered_ranks(wides: Mapping[str, pd.DataFrame],
                           fids: Sequence[str] | None = None
                           ) -> dict[str, pd.DataFrame]:
    """Rank every requested factor once and require one common ordered grid."""
    ids = tuple(sorted(map(str, fids if fids is not None else wides.keys())))
    if not ids or len(set(ids)) != len(ids):
        raise S7CompositeError("fids must be non-empty and unique")
    missing = [fid for fid in ids if fid not in wides]
    if missing:
        raise S7CompositeError(f"missing factor wides {missing[:10]}")
    first = wides[ids[0]]
    if first.index.has_duplicates or first.columns.has_duplicates:
        raise S7CompositeError("wide axes must be unique")
    result: dict[str, pd.DataFrame] = {}
    for fid in ids:
        wide = wides[fid]
        if not wide.index.equals(first.index) or not wide.columns.equals(first.columns):
            raise S7CompositeError(f"{fid}: wide axes differ from the canonical grid")
        result[fid] = centered_pct_rank(wide)
    return result


def _add_terms(terms: Sequence[pd.DataFrame], divisor: float) -> pd.DataFrame:
    """Apply the frozen exp33 missing policy and only then replace remaining NaN."""
    if not terms:
        raise S7CompositeError("cannot combine an empty set of terms")
    total = terms[0] / divisor
    for term in terms[1:]:
        total = total.add(term / divisor, fill_value=0.0)
    return total.fillna(0.0).astype(np.float64, copy=False)


def _membership_groups(membership: pd.DataFrame
                       ) -> list[tuple[int, pd.DataFrame]]:
    required = {"cluster_id", "cluster_size", "fid", "sign_fit",
                "is_medoid", "is_best_fit"}
    missing = required - set(membership.columns)
    if missing:
        raise S7CompositeError(f"membership misses columns {sorted(missing)}")
    if membership.empty:
        raise S7CompositeError("membership is empty")
    ordered = membership.sort_values(["cluster_id", "fid"], kind="stable")
    clusters = sorted(int(value) for value in ordered["cluster_id"].unique())
    if clusters != list(range(len(clusters))):
        raise S7CompositeError(f"cluster ids are not canonical: {clusters}")
    groups: list[tuple[int, pd.DataFrame]] = []
    for cluster_id, part in ordered.groupby("cluster_id", sort=True):
        declared = set(int(value) for value in part["cluster_size"])
        if declared != {len(part)}:
            raise S7CompositeError(
                f"cluster {cluster_id}: cluster_size {sorted(declared)} != {len(part)}"
            )
        signs = set(float(value) for value in part["sign_fit"])
        if not signs <= {-1.0, 1.0}:
            raise S7CompositeError(f"cluster {cluster_id}: invalid sign_fit {signs}")
        groups.append((int(cluster_id), part))
    return groups


def build_output_features(centered_ranks: Mapping[str, pd.DataFrame],
                          membership: pd.DataFrame, representative: str, *,
                          fill_missing: bool = True) -> tuple[pd.DataFrame, ...]:
    """Build the K real or synthetic output features for one representative.

    Signs are applied to every real factor.  For ``cluster_mean`` the division is
    within a cluster, so a large cluster still contributes one output feature.
    """
    if representative not in REPRESENTATIVES:
        raise S7CompositeError(f"unknown representative {representative!r}")
    groups = _membership_groups(membership)
    outputs: list[pd.DataFrame] = []
    reference_axes: tuple[pd.Index, pd.Index] | None = None
    for cluster_id, part in groups:
        terms: list[pd.DataFrame] = []
        if representative == "cluster_mean":
            chosen = part
        else:
            flag = "is_medoid" if representative == "medoid" else "is_best_fit"
            chosen = part.loc[part[flag].astype(bool)]
            if len(chosen) != 1:
                raise S7CompositeError(
                    f"cluster {cluster_id}: {flag} must select exactly one factor"
                )
        for row in chosen.itertuples(index=False):
            fid = str(row.fid)
            if fid not in centered_ranks:
                raise S7CompositeError(f"centered rank cache misses {fid}")
            feature = centered_ranks[fid]
            axes = (feature.index, feature.columns)
            if reference_axes is None:
                reference_axes = axes
            elif not axes[0].equals(reference_axes[0]) or not axes[1].equals(reference_axes[1]):
                raise S7CompositeError(f"{fid}: centred-rank axes differ")
            terms.append(feature * float(row.sign_fit))
        divisor = float(len(part)) if representative == "cluster_mean" else 1.0
        output = _add_terms(terms, divisor)
        if not fill_missing:
            # ``_add_terms`` follows the composite policy.  The option exists for
            # callers wanting the selected raw feature, but never for S7 metrics.
            output = terms[0] if len(terms) == 1 else output
        outputs.append(output)
    return tuple(outputs)


def build_composite(centered_ranks: Mapping[str, pd.DataFrame],
                    membership: pd.DataFrame, representative: str, *,
                    dates: pd.Index | None = None,
                    secids: pd.Index | None = None) -> pd.DataFrame:
    """Give every cluster weight exactly ``1/K`` and return finite float64 scores."""
    outputs = build_output_features(centered_ranks, membership, representative)
    score = _add_terms(outputs, float(len(outputs)))
    if dates is not None:
        score = score.reindex(index=dates)
    if secids is not None:
        score = score.reindex(columns=secids)
    if score.to_numpy().dtype != np.float64:
        score = score.astype(np.float64)
    if not np.isfinite(score.to_numpy(dtype=np.float64, copy=False)).all():
        raise S7CompositeError("composite score contains NaN/inf")
    score.index.name = "begin"
    score.columns.name = "secid"
    return score


def output_feature_correlation(centered_ranks: Mapping[str, pd.DataFrame],
                               membership: pd.DataFrame, representative: str, *,
                               fit_dates: pd.Index) -> np.ndarray:
    """Correlation of the K output features, using FIT rows only."""
    outputs = build_output_features(centered_ranks, membership, representative)
    flattened = np.stack([
        feature.reindex(index=fit_dates).to_numpy(dtype=np.float64).ravel(order="C")
        for feature in outputs
    ])
    if not np.isfinite(flattened).all():
        raise S7CompositeError("FIT output features contain NaN/inf")
    corr = np.asarray(np.corrcoef(flattened), dtype=np.float64)
    if corr.ndim != 2 or corr.shape != (len(outputs), len(outputs)):
        raise S7CompositeError(f"output-feature corr has invalid shape {corr.shape}")
    if not np.isfinite(corr).all():
        raise S7CompositeError("output-feature corr contains NaN/inf")
    return corr


def validate_score_grid(score: pd.DataFrame, *, dates: pd.Index,
                        secids: pd.Index, expected_bars: int | None = None,
                        expected_secids: int | None = None) -> pd.DataFrame:
    """Require exact ordered axes, float64, and a completely finite score grid."""
    if not isinstance(score, pd.DataFrame):
        raise S7CompositeError("score grid must be a pandas DataFrame")
    if expected_bars is not None and len(dates) != int(expected_bars):
        raise S7CompositeError(f"date axis has {len(dates)} bars, expected {expected_bars}")
    if expected_secids is not None and len(secids) != int(expected_secids):
        raise S7CompositeError(
            f"secid axis has {len(secids)} names, expected {expected_secids}"
        )
    if not score.index.equals(dates) or not score.columns.equals(secids):
        raise S7CompositeError("score grid axes/order differ from the canonical grid")
    values = score.to_numpy(copy=False)
    if values.dtype != np.float64:
        raise S7CompositeError(f"score grid must be float64, got {values.dtype}")
    if not np.isfinite(values).all():
        raise S7CompositeError("score grid contains NaN/inf")
    return score


def _axis_token(value: object) -> str:
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return pd.Timestamp(value).isoformat()
    return str(value)


def composite_score_sha256(score: pd.DataFrame) -> str:
    """Hash canonically sorted axes and little-endian float64 score bytes."""
    if not isinstance(score, pd.DataFrame) or score.index.has_duplicates \
            or score.columns.has_duplicates:
        raise S7CompositeError("score hash requires unique DataFrame axes")
    ordered = score.sort_index(axis=0).sort_index(axis=1)
    values = ordered.to_numpy(copy=False)
    if values.dtype != np.float64 or not np.isfinite(values).all():
        raise S7CompositeError("score hash requires finite float64 values")
    header = json.dumps({
        "shape": list(values.shape),
        "index": [_axis_token(value) for value in ordered.index],
        "columns": [_axis_token(value) for value in ordered.columns],
        "dtype": "float64-le",
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    payload = np.ascontiguousarray(values, dtype="<f8").tobytes(order="C")
    digest = hashlib.sha256()
    digest.update(len(header).to_bytes(8, "little"))
    digest.update(header)
    digest.update(payload)
    return digest.hexdigest()


# Backwards-friendly aliases for callers that use the nouns from the protocol.
score_sha256 = composite_score_sha256
equal_cluster_composite = build_composite
