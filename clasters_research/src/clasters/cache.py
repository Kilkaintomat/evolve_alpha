"""Atomic cache for the once-per-input S2 geometry.

Purpose: key, save and reload immutable geometry without repeating preprocessing.
Inputs:  config/input fingerprints and a clasters.geometry.Geometry instance.
Outputs: NPZ arrays and an adjacent JSON geometry manifest under artifacts/cache/.
Plan:    clasters_research/AGENT_PLAN.md, sections 2, 5, 8 and S2.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from . import config as config_mod
from . import paths
from .data import Universe, Windows
from .geometry import Geometry


@dataclass(frozen=True)
class CacheFiles:
    """All paths belonging to one immutable geometry cache key."""

    key: str
    arrays: Path
    manifest: Path
    checks: Path


def _numeric_only(spec: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:
    """Только поля, способные изменить числа: пояснения в ключ кэша не входят."""
    return {key: spec[key] for key in keys if key in spec}


def cache_key(cfg: dict[str, Any], universe: Universe,
              environment: dict[str, Any] | None = None) -> str:
    """Hash every input that can change the S2 geometry or its blocking control."""
    similarity = cfg["similarity"]
    payload = {
        "cache_version": 2,
        "wides_manifest_sha256": universe.wides_manifest_sha256,
        "base_fids_sha256": universe.base_fids_sha256,
        "strong_fids_sha256": universe.strong_fids_sha256,
        "library_fingerprint": universe.library_fingerprint,
        "fit": _numeric_only(cfg["windows"]["fit"],
                             ("start", "end", "expected_bars", "tail_trim_bars",
                              "dates_sha256")),
        "preprocess": {
            "winsorize": similarity["preprocess"]["winsorize"],
            "normalize": similarity["preprocess"]["normalize"],
        },
        "flatten": _numeric_only(similarity["flatten"], ("order", "axes")),
        "similarity_contract": {
            "n_points": similarity["n_points"],
            "corr": _numeric_only(similarity["corr"],
                                  ("estimator", "dtype", "shape", "universe")),
            "distance": _numeric_only(similarity["distance"], ("name", "formula", "shape")),
            "kernel": _numeric_only(similarity["kernel"], ("name", "formula", "shape")),
        },
        "embedding_contract": {
            "method": cfg["embedding"]["method"],
            "scaling": cfg["embedding"]["scaling"],
            "eigen_rel_tol_rule": cfg["embedding"]["eigen_rel_tol_rule"],
        },
        # §5.6 блокирующий: при попадании в кэш diagnostics берутся из прежнего манифеста,
        # поэтому изменение самих эталонных чисел обязано инвалидировать кэш, иначе
        # контроль сверится со старым эталоном молча.
        "reference_control": _numeric_only(
            cfg["reference_controls"]["full_k347_structure"],
            ("mean_abs_corr", "p90_abs_corr", "max_abs_corr", "effective_rank"),
        ),
        "numeric_environment": {
            "python_version": (environment or {}).get("python_version"),
            "system": (environment or {}).get("system"),
            "machine": (environment or {}).get("machine"),
            "library_versions": (environment or {}).get("library_versions", {}),
            "blas": (environment or {}).get("blas"),
        },
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]


def files(key: str) -> CacheFiles:
    """Resolve guarded cache paths for a key."""
    if len(key) != 24 or any(char not in "0123456789abcdef" for char in key):
        raise ValueError(f"некорректный cache key: {key!r}")
    root = paths.CACHE_DIR
    return CacheFiles(
        key=key,
        arrays=paths.guard_write(root / f"geometry__{key}.npz"),
        manifest=paths.guard_write(root / f"geometry__{key}.json"),
        checks=paths.guard_write(root / f"checks__{key}.json"),
    )


def exists(cache_files: CacheFiles) -> bool:
    """A cache is usable only when both arrays and manifest exist."""
    return cache_files.arrays.is_file() and cache_files.manifest.is_file()


def save_arrays(cache_files: CacheFiles, geometry: Geometry) -> Path:
    """Atomically save every array needed by S3-S11."""
    def writer(handle) -> None:
        np.savez(
            handle,
            base_fids=np.asarray(geometry.base_fids, dtype="U8"),
            strong_fids=np.asarray(geometry.strong_fids, dtype="U8"),
            corr_base=geometry.corr_base,
            corr=geometry.corr,
            d_abs=geometry.d_abs,
            k_abs=geometry.k_abs,
            embedding=geometry.embedding,
            eigenvalues=geometry.eigenvalues,
            kept=geometry.kept,
        )

    return paths.atomic_write_with(cache_files.arrays, writer)


def load_arrays(cache_files: CacheFiles) -> dict[str, np.ndarray]:
    """Load an NPZ without pickle and detach arrays from the closed archive."""
    with np.load(paths.guard_read(cache_files.arrays), allow_pickle=False) as archive:
        return {name: np.asarray(archive[name]).copy() for name in archive.files}


def build_manifest(cfg: dict[str, Any], universe: Universe, windows: Windows,
                   geometry: Geometry, cache_files: CacheFiles,
                   checks: list[dict[str, Any]]) -> dict[str, Any]:
    """Build the complete S2 geometry manifest; writing is a separate atomic step."""
    return {
        "schema_version": "1.0.0",
        "research_id": cfg["research_id"],
        "stage": "complete",
        "produced_by": "clasters_research/run.py preflight",
        "config": {"path": "clasters_research/config.json",
                   "sha256": config_mod.sha256()},
        "cache_key": cache_files.key,
        "inputs": {
            "wides_dir": cfg["inputs"]["wides_dir"],
            "wides_manifest_sha256": universe.wides_manifest_sha256,
            "wide_files_verified": universe.wide_files_verified,
            "n_base_factors": len(universe.base_fids),
            "n_strong_factors": len(universe.strong_fids),
            "base_fids_sha256": universe.base_fids_sha256,
            "strong_fids_sha256": universe.strong_fids_sha256,
            "library_fingerprint": universe.library_fingerprint,
        },
        "windows": {
            "fit": {"start": str(windows.fit_dates.min().date()),
                    "end": str(windows.fit_dates.max().date()),
                    "n_bars": len(windows.fit_dates),
                    "dates_sha256": windows.fit_dates_sha256},
            "val": {"start": str(windows.val_book_dates.min().date()),
                    "end": str(windows.val_book_dates.max().date()),
                    "n_book_bars": len(windows.val_book_dates),
                    "n_rankic_bars": len(windows.val_rankic_dates)},
            "no_overlap": bool(windows.fit_dates.max() < windows.val_book_dates.min()),
            "n_secids": len(windows.columns),
            "flatten_order": "C(begin, secid)",
        },
        "geometry": dict(geometry.diagnostics),
        "arrays": {
            "path": paths.rel(cache_files.arrays),
            "dtype": "float64",
            "corr_base_shape": list(geometry.corr_base.shape),
            "corr_shape": list(geometry.corr.shape),
            "d_abs_shape": list(geometry.d_abs.shape),
            "k_abs_shape": list(geometry.k_abs.shape),
            "embedding_shape": list(geometry.embedding.shape),
            "spectrum_length": len(geometry.eigenvalues),
        },
        "checks": checks,
    }


def save_json(path: Path, payload: dict[str, Any]) -> Path:
    """Atomically save human-readable UTF-8 JSON using the global path guard."""
    text = json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=False) + "\n"
    return paths.atomic_write_text(path, text)
