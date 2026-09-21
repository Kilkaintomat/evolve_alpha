"""Shared sign-invariant geometry built once from FIT factor values.

Purpose: reproduce the exp33 base correlation control, extract strong geometry,
         and derive D_abs, K_abs and exact Euclidean coordinates E.
Inputs:  normalized base matrix plus canonical base/strong factor identifiers.
Outputs: float64 matrices, spectrum, embedding and diagnostic scalars.
Plan:    clasters_research/AGENT_PLAN.md, sections 3.4, 5 and S2.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from . import config as config_mod
from .data import Universe


class GeometryError(RuntimeError):
    """The normalized matrix or derived geometry violates a hard invariant."""


@dataclass(frozen=True)
class Geometry:
    """All shared arrays consumed by clustering and structural metrics."""

    base_fids: tuple[str, ...]
    strong_fids: tuple[str, ...]
    corr_base: np.ndarray
    corr: np.ndarray
    d_abs: np.ndarray
    k_abs: np.ndarray
    embedding: np.ndarray
    eigenvalues: np.ndarray
    kept: np.ndarray
    diagnostics: dict[str, Any]


def effective_rank(corr: np.ndarray) -> float:
    """Participation-ratio effective rank, matching exp33 set_structure."""
    eigenvalues = np.linalg.eigvalsh(np.asarray(corr, dtype=np.float64))
    denominator = float(np.square(eigenvalues).sum())
    if denominator == 0.0:
        return float("nan")
    return float(eigenvalues.sum() ** 2 / denominator)


def structural_summary(corr: np.ndarray) -> dict[str, float]:
    """The four published full_K347 control statistics."""
    matrix = np.asarray(corr, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1] or matrix.shape[0] < 2:
        raise GeometryError(f"corr должна быть квадратной >=2, получено {matrix.shape}")
    off_diagonal = np.abs(matrix[~np.eye(len(matrix), dtype=bool)])
    return {
        "mean_abs_corr": float(off_diagonal.mean()),
        "p90_abs_corr": float(np.quantile(off_diagonal, 0.9)),
        "max_abs_corr": float(off_diagonal.max()),
        "effective_rank": effective_rank(matrix),
    }


def _relative_deltas(observed: dict[str, float], expected: dict[str, Any]) -> dict[str, float]:
    fields = ("mean_abs_corr", "p90_abs_corr", "max_abs_corr", "effective_rank")
    return {
        field: float(abs(observed[field] - float(expected[field]))
                     / max(abs(float(expected[field])), np.finfo(np.float64).tiny))
        for field in fields
    }


def build(normalized_base: np.ndarray, universe: Universe,
          cfg: dict[str, Any]) -> Geometry:
    """Build base control and strong clustering geometry without any VAL input."""
    values = np.asarray(normalized_base, dtype=np.float64)
    expected = (len(universe.base_fids), values.shape[1] if values.ndim == 2 else -1)
    if values.ndim != 2 or values.shape[0] != len(universe.base_fids):
        raise GeometryError(
            f"normalized_base имеет shape={values.shape}, ожидалось ({expected[0]}, n_obs)"
        )
    if not np.isfinite(values).all():
        raise GeometryError("normalized_base содержит NaN/inf после fillna(0)")

    corr_base = np.asarray(np.corrcoef(values), dtype=np.float64)
    position = {fid: index for index, fid in enumerate(universe.base_fids)}
    strong_positions = [position[fid] for fid in universe.strong_fids]
    corr = np.asarray(corr_base[np.ix_(strong_positions, strong_positions)], dtype=np.float64)

    d_abs = np.asarray(1.0 - np.abs(corr), dtype=np.float64)
    np.fill_diagonal(d_abs, 0.0)
    k_abs = np.asarray(np.square(corr), dtype=np.float64)

    eigenvalues_ascending, eigenvectors_ascending = np.linalg.eigh(k_abs)
    order = np.argsort(eigenvalues_ascending, kind="stable")[::-1]
    eigenvalues = np.asarray(eigenvalues_ascending[order], dtype=np.float64)
    eigenvectors = np.asarray(eigenvectors_ascending[:, order], dtype=np.float64)
    lambda_max = float(eigenvalues[0]) if len(eigenvalues) else 0.0
    relative_tol = config_mod.eigen_rel_tol(len(universe.strong_fids))
    absolute_tol = relative_tol * max(lambda_max, 0.0)
    kept = eigenvalues > absolute_tol
    positive = np.clip(eigenvalues[kept], 0.0, None)
    embedding = eigenvectors[:, kept] * np.sqrt(positive)[None, :]

    abs_spectrum_sum = float(np.abs(eigenvalues).sum())
    negative_mass = float(np.abs(eigenvalues[eigenvalues < 0.0]).sum())
    negative_mass_fraction = negative_mass / abs_spectrum_sum if abs_spectrum_sum else 0.0
    positive_mass = float(np.clip(eigenvalues, 0.0, None).sum())
    kept_mass = float(positive.sum())
    row_norms = np.linalg.norm(embedding, axis=1)

    base_summary = structural_summary(corr_base)
    base_expected = cfg["reference_controls"]["full_k347_structure"]
    base_deltas = _relative_deltas(base_summary, base_expected)

    diagnostics: dict[str, Any] = {
        "corr_finite": bool(np.isfinite(corr).all()),
        "corr_symmetry_max_abs_delta": float(np.max(np.abs(corr - corr.T))),
        "corr_diag_max_abs_delta": float(np.max(np.abs(np.diag(corr) - 1.0))),
        "embedding_dim": int(embedding.shape[1]),
        "embedding_eigen_rel_tol": float(relative_tol),
        "embedding_eigen_abs_tol": float(absolute_tol),
        "spectrum_length": int(len(eigenvalues)),
        "spectrum_max": float(eigenvalues.max()),
        "spectrum_min": float(eigenvalues.min()),
        "spectrum_positive_count": int(np.count_nonzero(eigenvalues > 0.0)),
        "embedding_kept_fraction": kept_mass / positive_mass if positive_mass else 0.0,
        "embedding_negative_mass_fraction": float(negative_mass_fraction),
        "embedding_row_norm_min": float(row_norms.min()),
        "embedding_row_norm_max": float(row_norms.max()),
        "embedding_row_norm_max_abs_delta": float(np.max(np.abs(row_norms - 1.0))),
        "base_structure": base_summary,
        "base_structure_relative_deltas": base_deltas,
        "base_structure_max_relative_delta": float(max(base_deltas.values())),
    }

    return Geometry(
        base_fids=universe.base_fids,
        strong_fids=universe.strong_fids,
        corr_base=corr_base,
        corr=corr,
        d_abs=d_abs,
        k_abs=k_abs,
        embedding=np.asarray(embedding, dtype=np.float64),
        eigenvalues=eigenvalues,
        kept=np.asarray(kept, dtype=bool),
        diagnostics=diagnostics,
    )


def distance_identity_max_abs_delta(geometry: Geometry) -> float:
    """Check ||E_i-E_j||² = 2-2*corr² over the full strong matrix."""
    embedding = geometry.embedding
    squared_norm = np.square(embedding).sum(axis=1)
    squared_distance = squared_norm[:, None] + squared_norm[None, :] - 2.0 * (
        embedding @ embedding.T
    )
    target = 2.0 - 2.0 * geometry.k_abs
    return float(np.max(np.abs(squared_distance - target)))
