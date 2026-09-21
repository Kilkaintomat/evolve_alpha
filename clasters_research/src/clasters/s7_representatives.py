"""S7 representatives and the enriched cluster-membership table.

This module is deliberately independent of VAL data.  It consumes a canonical
partition, the FIT ``d_abs`` matrix and the already published FIT-only factor
statistics.  Consequently ``best_fit`` cannot accidentally turn into a VAL
selector.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd


REPRESENTATIVES = ("medoid", "best_fit", "cluster_mean")


class S7RepresentativeError(RuntimeError):
    """A partition or FIT-only representative input violates the S7 contract."""


@dataclass(frozen=True)
class RepresentativeSelection:
    """Chosen real factor per cluster; cluster means intentionally have no fid."""

    medoid: tuple[str, ...]
    best_fit: tuple[str, ...]

    def for_kind(self, representative: str) -> tuple[str, ...] | None:
        if representative == "medoid":
            return self.medoid
        if representative == "best_fit":
            return self.best_fit
        if representative == "cluster_mean":
            return None
        raise S7RepresentativeError(f"unknown representative {representative!r}")


def validate_factor_stats(frame: pd.DataFrame, *, expected_n: int | None = None,
                          required_fids: Sequence[str] | None = None) -> pd.DataFrame:
    """Validate and canonicalise the immutable FIT-only factor statistics."""
    if not isinstance(frame, pd.DataFrame):
        raise S7RepresentativeError("factor_stats must be a pandas DataFrame")
    needed = {"fid", "abs_icir", "sign_fit"}
    missing = needed - set(frame.columns)
    if missing:
        raise S7RepresentativeError(f"factor_stats misses columns {sorted(missing)}")
    out = frame.copy()
    out["fid"] = out["fid"].astype(str)
    if out["fid"].duplicated().any():
        duplicates = sorted(out.loc[out["fid"].duplicated(False), "fid"].unique())
        raise S7RepresentativeError(f"factor_stats has duplicate fid {duplicates[:10]}")
    if expected_n is not None and len(out) != int(expected_n):
        raise S7RepresentativeError(
            f"factor_stats has {len(out)} rows instead of {int(expected_n)}"
        )
    for column in ("abs_icir", "sign_fit"):
        out[column] = pd.to_numeric(out[column], errors="coerce").astype(np.float64)
        if not np.isfinite(out[column].to_numpy()).all():
            raise S7RepresentativeError(f"factor_stats.{column} contains NaN/inf")
    signs = set(out["sign_fit"].tolist())
    if not signs <= {-1.0, 1.0}:
        raise S7RepresentativeError(
            f"factor_stats.sign_fit must contain only -1/+1, got {sorted(signs)}"
        )
    if (out["abs_icir"] < 0.0).any():
        raise S7RepresentativeError("factor_stats.abs_icir must be non-negative")
    if required_fids is not None:
        required = {str(fid) for fid in required_fids}
        absent = sorted(required - set(out["fid"]))
        if absent:
            raise S7RepresentativeError(f"factor_stats misses partition fid {absent[:10]}")
    return out.sort_values("fid", kind="stable").reset_index(drop=True)


def _partition_inputs(labels: Sequence[int], fids: Sequence[str], d_abs: np.ndarray
                      ) -> tuple[np.ndarray, tuple[str, ...], np.ndarray, int]:
    ids = tuple(str(fid) for fid in fids)
    if len(ids) < 1 or len(set(ids)) != len(ids):
        raise S7RepresentativeError("partition fid must be non-empty and unique")
    y = np.asarray(labels)
    if y.ndim != 1 or y.size != len(ids) or not np.issubdtype(y.dtype, np.integer):
        raise S7RepresentativeError("labels must be a one-dimensional integer vector")
    y = y.astype(np.int64, copy=False)
    unique = np.unique(y)
    if unique.size == 0 or not np.array_equal(unique, np.arange(unique.size)):
        raise S7RepresentativeError(
            f"cluster ids must be canonical 0..K-1, got {unique.tolist()}"
        )
    distance = np.asarray(d_abs)
    if distance.dtype != np.float64:
        raise S7RepresentativeError(f"d_abs must be float64, got {distance.dtype}")
    if distance.shape != (len(ids), len(ids)) or not np.isfinite(distance).all():
        raise S7RepresentativeError(
            f"d_abs must be a finite {len(ids)}x{len(ids)} matrix"
        )
    if float(distance.min()) < 0.0:
        raise S7RepresentativeError("d_abs contains a negative distance")
    if float(np.max(np.abs(distance - distance.T))) > 1e-12:
        raise S7RepresentativeError("d_abs is not symmetric")
    if float(np.max(np.abs(np.diag(distance)))) > 1e-12:
        raise S7RepresentativeError("d_abs diagonal is not zero")
    return y, ids, distance, int(unique.size)


def build_cluster_membership(labels: Sequence[int], fids: Sequence[str],
                             d_abs: np.ndarray, factor_stats: pd.DataFrame, *,
                             run_id: str = "", algorithm: str = "",
                             k: int | None = None) -> pd.DataFrame:
    """Build the frozen, stably sorted S7 membership table.

    The medoid minimises mean within-cluster ``d_abs`` (including its zero
    diagonal, which does not affect ordering).  Both ties are resolved by fid.
    """
    y, ids, distance, found_k = _partition_inputs(labels, fids, d_abs)
    if k is not None and int(k) != found_k:
        raise S7RepresentativeError(f"partition has K={found_k}, expected {int(k)}")
    stats = validate_factor_stats(factor_stats, required_fids=ids).set_index("fid")
    rows: list[dict[str, Any]] = []
    for cluster_id in range(found_k):
        positions = np.flatnonzero(y == cluster_id)
        cluster_fids = np.asarray([ids[pos] for pos in positions], dtype=object)
        means = distance[np.ix_(positions, positions)].mean(axis=1)
        order_medoid = sorted(range(len(positions)), key=lambda pos: (
            float(means[pos]), str(cluster_fids[pos]),
        ))
        medoid_fid = str(cluster_fids[order_medoid[0]])
        order_best = sorted(range(len(positions)), key=lambda pos: (
            -float(stats.at[str(cluster_fids[pos]), "abs_icir"]),
            str(cluster_fids[pos]),
        ))
        best_fid = str(cluster_fids[order_best[0]])
        for local_pos, global_pos in enumerate(positions):
            fid = ids[int(global_pos)]
            rows.append({
                "run_id": str(run_id),
                "algorithm": str(algorithm),
                "k": found_k,
                "cluster_id": cluster_id,
                "cluster_size": int(len(positions)),
                "fid": fid,
                "sign_fit": float(stats.at[fid, "sign_fit"]),
                "abs_icir": float(stats.at[fid, "abs_icir"]),
                "mean_d_abs_within": float(means[local_pos]),
                "is_medoid": fid == medoid_fid,
                "is_best_fit": fid == best_fid,
                "is_noise": False,
                "membership_prob": np.nan,
            })
    return (pd.DataFrame(rows)
            .sort_values(["cluster_id", "fid"], kind="stable")
            .reset_index(drop=True))


def selections_from_membership(membership: pd.DataFrame) -> RepresentativeSelection:
    """Extract exactly one medoid and best-FIT fid per canonical cluster."""
    required = {"cluster_id", "fid", "is_medoid", "is_best_fit"}
    missing = required - set(membership.columns)
    if missing:
        raise S7RepresentativeError(f"membership misses columns {sorted(missing)}")
    ordered = membership.sort_values(["cluster_id", "fid"], kind="stable")
    medoid: list[str] = []
    best: list[str] = []
    for cluster_id, part in ordered.groupby("cluster_id", sort=True):
        medoids = part.loc[part["is_medoid"].astype(bool), "fid"].astype(str).tolist()
        bests = part.loc[part["is_best_fit"].astype(bool), "fid"].astype(str).tolist()
        if len(medoids) != 1 or len(bests) != 1:
            raise S7RepresentativeError(
                f"cluster {cluster_id}: expected one medoid/best_fit, got "
                f"{len(medoids)}/{len(bests)}"
            )
        medoid.append(medoids[0])
        best.append(bests[0])
    return RepresentativeSelection(tuple(medoid), tuple(best))


def select_representatives(labels: Sequence[int], fids: Sequence[str],
                           d_abs: np.ndarray, factor_stats: pd.DataFrame
                           ) -> RepresentativeSelection:
    """Convenience pure API for the two real-factor representatives."""
    return selections_from_membership(
        build_cluster_membership(labels, fids, d_abs, factor_stats)
    )


def factor_stat_maps(frame: pd.DataFrame) -> tuple[dict[str, float], dict[str, float]]:
    """Return immutable-style sign/quality mappings after full validation."""
    stats = validate_factor_stats(frame)
    return (
        dict(zip(stats["fid"], stats["sign_fit"], strict=True)),
        dict(zip(stats["fid"], stats["abs_icir"], strict=True)),
    )
