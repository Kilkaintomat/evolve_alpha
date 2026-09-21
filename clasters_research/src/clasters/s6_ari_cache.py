"""Shared moving-block FIT geometry cache for ARI_data.

Purpose: build the twenty bootstrap correlation matrices exactly once for all
         fixed-K methods without materialising twenty resampled factor cubes.
Inputs:  frozen config, successful S2 cache and normalized strong FIT wides.
Outputs: guarded NPZ plus JSON manifest under ``artifacts/cache``.
Plan:    clasters_research/AGENT_PLAN.md, sections 4, 6 and S6.

This module is computation-only.  It is imported lazily by the user-invoked
``prepare-ari-data`` command; importing ``run.py`` remains read-only.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np

from . import cache, config as config_mod, data, manifest as manifest_mod, paths, s2


S6_ARI_CACHE_CHECK_NAMES = (
    "ari_data_cache_shape",
    "ari_data_cache_finite",
    "ari_data_cache_symmetry",
    "ari_data_cache_diag",
    "ari_data_cache_date_index",
)


class AriDataCacheError(RuntimeError):
    """The source geometry, bootstrap draw or generated cache is invalid."""


@dataclass(frozen=True)
class AriDataCacheFiles:
    """Paths belonging to one immutable ARI-data cache key."""

    key: str
    arrays: Path
    manifest: Path


@dataclass(frozen=True)
class AriDataCacheResult:
    """Result returned after a user invokes ``prepare-ari-data``."""

    status: str
    files: AriDataCacheFiles
    manifest: dict[str, Any]
    from_cache: bool


def ari_data_cache_key(cfg: dict[str, Any], *, geometry_cache_key: str,
                       fit_dates_sha256: str) -> str:
    """Hash the S2 cache, exact FIT dates and complete ARI-data contract."""
    payload = {
        "cache_version": 1,
        "geometry_cache_key": str(geometry_cache_key),
        "fit_dates_sha256": str(fit_dates_sha256),
        "bootstrap_ari_data": cfg["bootstrap"]["ari_data"],
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]


def files(key: str) -> AriDataCacheFiles:
    """Resolve guarded cache paths for a validated hexadecimal key."""
    if len(key) != 24 or any(char not in "0123456789abcdef" for char in key):
        raise ValueError(f"некорректный ARI-data cache key: {key!r}")
    stem = f"ari_data_geometry__{key}"
    return AriDataCacheFiles(
        key=key,
        arrays=paths.guard_write(paths.CACHE_DIR / f"{stem}.npz"),
        manifest=paths.guard_write(paths.CACHE_DIR / f"{stem}.json"),
    )


def exists(cache_files: AriDataCacheFiles) -> bool:
    """Both the NPZ and its manifest are required for a cache hit."""
    return cache_files.arrays.is_file() and cache_files.manifest.is_file()


def bootstrap_date_indices(n_dates: int, spec: dict[str, Any]) -> np.ndarray:
    """Return the frozen moving-block draw as a read-only int64 matrix."""
    # Import only after the CLI has validated ALPHA_* and the isolated environment.
    from factor_research.exp_stats import block_index_matrix  # noqa: PLC0415

    indices = block_index_matrix(
        int(n_dates),
        block=int(spec["block_bars"]),
        n_boot=int(spec["n_repeat"]),
        seed=int(spec["seed"]),
    )
    out = np.asarray(indices, dtype=np.int64)
    expected = (int(spec["n_repeat"]), int(n_dates))
    if out.shape != expected:
        raise AriDataCacheError(f"block_index_matrix shape={out.shape}, ожидалось {expected}")
    if out.size and (int(out.min()) < 0 or int(out.max()) >= n_dates):
        raise AriDataCacheError("block_index_matrix содержит индекс вне FIT")
    out.flags.writeable = False
    return out


def bootstrap_correlations(normalized: np.ndarray, *, n_dates: int, n_secids: int,
                           date_index: np.ndarray, date_chunk: int = 32) -> np.ndarray:
    """Compute bootstrap correlations from per-date sufficient statistics.

    A moving-block draw repeats whole dates.  For each date we therefore need only
    the factor sums and cross-products over securities.  Aggregating those with the
    date multiplicities is algebraically identical to ``np.corrcoef`` on each
    materialised resample, while peak memory contains one normalized strong matrix,
    one small date chunk and the twenty 263x263 outputs.
    """
    values = np.asarray(normalized, dtype=np.float64)
    indices = np.asarray(date_index, dtype=np.int64)
    if values.ndim != 2:
        raise AriDataCacheError(f"normalized должен быть 2D, получено {values.shape}")
    if n_dates < 1 or n_secids < 1 or values.shape[1] != n_dates * n_secids:
        raise AriDataCacheError(
            f"normalized shape={values.shape} несовместим с dates={n_dates}, secids={n_secids}"
        )
    if indices.ndim != 2 or indices.shape[1] != n_dates:
        raise AriDataCacheError(
            f"date_index shape={indices.shape}, ожидалось (n_repeat, {n_dates})"
        )
    if not np.isfinite(values).all():
        raise AriDataCacheError("normalized strong содержит NaN/inf")
    if date_chunk < 1:
        raise ValueError("date_chunk должен быть положительным")

    n_repeat = indices.shape[0]
    n_factors = values.shape[0]
    cube = values.reshape(n_factors, n_dates, n_secids)
    multiplicity = np.zeros((n_repeat, n_dates), dtype=np.int64)
    for repeat, row in enumerate(indices):
        multiplicity[repeat] = np.bincount(row, minlength=n_dates)

    total_sum = np.zeros((n_repeat, n_factors), dtype=np.float64)
    total_cross = np.zeros((n_repeat, n_factors, n_factors), dtype=np.float64)
    for start in range(0, n_dates, date_chunk):
        stop = min(start + date_chunk, n_dates)
        block = cube[:, start:stop, :]
        date_sum = np.sum(block, axis=2, dtype=np.float64).T
        date_cross = np.einsum("fds,gds->dfg", block, block, optimize=True)
        weights = multiplicity[:, start:stop]
        total_sum += weights @ date_sum
        total_cross += np.einsum("rd,dfg->rfg", weights, date_cross, optimize=True)

    n_observations = float(n_dates * n_secids)
    centered = total_cross - np.einsum(
        "rf,rg->rfg", total_sum, total_sum, optimize=True,
    ) / n_observations
    variance_sum = np.diagonal(centered, axis1=1, axis2=2).copy()
    if np.any(variance_sum <= 0.0):
        where = np.argwhere(variance_sum <= 0.0)[0]
        raise AriDataCacheError(
            f"нулевая дисперсия в bootstrap repeat={int(where[0])}, factor={int(where[1])}"
        )
    denominator = np.sqrt(
        variance_sum[:, :, None] * variance_sum[:, None, :],
    )
    corr = np.asarray(centered / denominator, dtype=np.float64)
    if not np.isfinite(corr).all():
        raise AriDataCacheError("bootstrap corr содержит NaN/inf")
    # np.corrcoef, the frozen full-FIT reference, clips rounding overshoot to the
    # mathematical correlation interval.  Match that behavior before D_abs is
    # derived; otherwise a value such as 1 + eps would become a negative distance.
    np.clip(corr, -1.0, 1.0, out=corr)
    diagonal = np.arange(n_factors)
    corr[:, diagonal, diagonal] = 1.0
    return corr


def evaluate_checks(cfg: dict[str, Any], corr_boot: np.ndarray,
                    date_index: np.ndarray) -> list[dict[str, Any]]:
    """Apply the pre-registered finite/symmetry/diagonal cache checks."""
    corr = np.asarray(corr_boot, dtype=np.float64)
    expected = (
        int(cfg["bootstrap"]["ari_data"]["n_repeat"]),
        int(cfg["similarity"]["n_points"]),
        int(cfg["similarity"]["n_points"]),
    )
    shape_ok = corr.shape == expected
    finite = bool(np.isfinite(corr).all()) if shape_ok else False
    symmetry = float(np.max(np.abs(corr - np.swapaxes(corr, 1, 2)))) \
        if shape_ok and finite else float("inf")
    diagonal = float(np.max(np.abs(np.diagonal(corr, axis1=1, axis2=2) - 1.0))) \
        if shape_ok and finite else float("inf")
    sym_tol = float(cfg["tolerances"]["corr_symmetry_atol"])
    diag_tol = float(cfg["tolerances"]["corr_diag_atol"])
    index_ok = bool(
        date_index.shape == (expected[0], int(cfg["windows"]["fit"]["expected_bars"]))
        and (date_index.size == 0 or (
            int(date_index.min()) >= 0
            and int(date_index.max()) < int(cfg["windows"]["fit"]["expected_bars"])
        ))
    )
    return [
        {"name": "ari_data_cache_shape",
         "status": "PASS" if shape_ok else "BLOCKED",
         "observed": list(corr.shape), "expected": list(expected)},
        {"name": "ari_data_cache_finite",
         "status": "PASS" if finite else "BLOCKED",
         "observed": finite, "expected": True},
        {"name": "ari_data_cache_symmetry",
         "status": "PASS" if symmetry <= sym_tol else "BLOCKED",
         "observed": symmetry, "expected": {"max_abs_delta": sym_tol}},
        {"name": "ari_data_cache_diag",
         "status": "PASS" if diagonal <= diag_tol else "BLOCKED",
         "observed": diagonal, "expected": {"max_abs_delta": diag_tol}},
        {"name": "ari_data_cache_date_index",
         "status": "PASS" if index_ok else "BLOCKED",
         "observed": list(date_index.shape),
         "expected": [expected[0], int(cfg["windows"]["fit"]["expected_bars"])]},
    ]


def _overall_status(checks: list[dict[str, Any]]) -> str:
    return "PASS" if checks and all(item["status"] == "PASS" for item in checks) else "BLOCKED"


def _save_arrays(cache_files: AriDataCacheFiles, corr_boot: np.ndarray,
                 date_index: np.ndarray) -> Path:
    def writer(handle) -> None:
        np.savez(handle, corr_boot=np.asarray(corr_boot, dtype=np.float64),
                 date_index=np.asarray(date_index, dtype=np.int64))

    return paths.atomic_write_with(cache_files.arrays, writer)


def _load_existing(cfg: dict[str, Any],
                   cache_files: AriDataCacheFiles) -> dict[str, Any]:
    manifest = json.loads(paths.guard_read(cache_files.manifest).read_text(encoding="utf-8"))
    if manifest.get("cache_key") != cache_files.key:
        raise AriDataCacheError("ARI-data manifest содержит другой cache_key")
    actual = data.sha256_file(cache_files.arrays)
    expected = manifest.get("arrays", {}).get("sha256")
    if actual != expected:
        raise AriDataCacheError(f"ARI-data NPZ sha256 {actual} != manifest {expected}")
    errors = config_mod.validate_ari_data_manifest(manifest)
    if errors:
        raise AriDataCacheError("ARI-data manifest invalid: " + "; ".join(errors))
    with np.load(paths.guard_read(cache_files.arrays), allow_pickle=False) as archive:
        if set(archive.files) != {"corr_boot", "date_index"}:
            raise AriDataCacheError(
                f"ARI-data NPZ keys={sorted(archive.files)}, ожидались corr_boot/date_index"
            )
        corr_boot = np.asarray(archive["corr_boot"]).copy()
        date_index = np.asarray(archive["date_index"]).copy()
    if corr_boot.dtype != np.float64 or date_index.dtype != np.int64:
        raise AriDataCacheError(
            "ARI-data NPZ dtype расходится с контрактом: "
            f"corr_boot={corr_boot.dtype}, date_index={date_index.dtype}"
        )
    recomputed = evaluate_checks(cfg, corr_boot, date_index)
    names = tuple(item["name"] for item in manifest["checks"])
    if names != S6_ARI_CACHE_CHECK_NAMES:
        raise AriDataCacheError(
            f"ARI-data check names={names}, ожидалось {S6_ARI_CACHE_CHECK_NAMES}"
        )
    status = _overall_status(recomputed)
    if status != manifest["status"]:
        raise AriDataCacheError(
            f"ARI-data arrays дают status={status}, manifest сообщает {manifest['status']}"
        )
    stored_statuses = tuple(item["status"] for item in manifest["checks"])
    recomputed_statuses = tuple(item["status"] for item in recomputed)
    if stored_statuses != recomputed_statuses:
        raise AriDataCacheError(
            "ARI-data check statuses не воспроизводятся из NPZ: "
            f"manifest={stored_statuses}, arrays={recomputed_statuses}"
        )
    return manifest


def load_cached(cfg: dict[str, Any],
                cache_files: AriDataCacheFiles) -> dict[str, Any]:
    """Validate an existing ARI-data cache and return its manifest, building nothing.

    S9 needs the read-only half of ``run_prepare``: a run must fail loudly when the
    shared cache is missing instead of silently rebuilding it inside a clustering run.
    """
    if not exists(cache_files):
        raise AriDataCacheError(
            "ARI-data cache не найден; сначала выполните run.py prepare-ari-data"
        )
    return _load_existing(cfg, cache_files)


def run_prepare(cfg: dict[str, Any], *, force_rebuild: bool = False,
                progress: Callable[[str], None] | None = None) -> AriDataCacheResult:
    """Build or validate the shared cache when explicitly invoked by the user."""
    emit = progress or (lambda _message: None)
    config_errors = config_mod.validate_config(cfg)
    if config_errors:
        raise data.DataContractError("config invalid: " + "; ".join(config_errors))
    paths.apply_runtime_env(create=True)
    s2.validate_process_environment(cfg)

    universe = data.load_universe(cfg, verify_wide_files=True, progress=emit)
    windows = data.inspect_windows(cfg, universe)
    environment = manifest_mod.environment_block(heavy=True)
    geometry_key = cache.cache_key(cfg, universe, environment)
    geometry_files = cache.files(geometry_key)
    if not cache.exists(geometry_files):
        raise AriDataCacheError(
            "совместимый S2 geometry cache не найден; сначала выполните run.py preflight"
        )
    geometry_manifest = json.loads(
        paths.guard_read(geometry_files.manifest).read_text(encoding="utf-8")
    )
    if geometry_manifest.get("status") == "BLOCKED":
        raise AriDataCacheError("S2 geometry cache имеет статус BLOCKED")
    geometry_sha256 = data.sha256_file(geometry_files.arrays)
    if geometry_sha256 != geometry_manifest.get("arrays", {}).get("sha256"):
        raise AriDataCacheError("S2 geometry cache sha256 расходится с manifest")

    key = ari_data_cache_key(
        cfg, geometry_cache_key=geometry_key, fit_dates_sha256=windows.fit_dates_sha256,
    )
    cache_files = files(key)
    if exists(cache_files) and not force_rebuild:
        emit(f"ARI-data cache hit: {paths.rel(cache_files.arrays)}")
        existing = _load_existing(cfg, cache_files)
        return AriDataCacheResult(str(existing["status"]), cache_files, existing, True)

    emit("ARI-data cache miss: loading and normalizing 263 strong FIT wides")
    normalized = data.normalized_factor_matrix(
        cfg, universe.strong_fids, windows, progress=emit,
    )
    spec = cfg["bootstrap"]["ari_data"]
    date_index = bootstrap_date_indices(len(windows.fit_dates), spec)
    emit("building 20 shared bootstrap correlation matrices")
    corr_boot = bootstrap_correlations(
        normalized,
        n_dates=len(windows.fit_dates),
        n_secids=len(windows.columns),
        date_index=date_index,
    )
    del normalized
    checks = evaluate_checks(cfg, corr_boot, date_index)
    status = _overall_status(checks)
    _save_arrays(cache_files, corr_boot, date_index)
    arrays_sha256 = data.sha256_file(cache_files.arrays)
    manifest = {
        "schema_version": "1.0.0",
        "research_id": cfg["research_id"],
        "stage": "complete",
        "produced_by": "clasters_research/run.py prepare-ari-data",
        "created_utc": manifest_mod.stamp(),
        "config": {"path": "clasters_research/config.json", "sha256": config_mod.sha256()},
        "cache_key": key,
        "geometry_cache": {"key": geometry_key,
                           "path": paths.rel(geometry_files.arrays),
                           "sha256": geometry_sha256},
        "inputs": {"n_factors": len(universe.strong_fids),
                   "strong_fids_sha256": universe.strong_fids_sha256,
                   "fit_dates_sha256": windows.fit_dates_sha256,
                   "n_dates": len(windows.fit_dates), "n_secids": len(windows.columns)},
        "bootstrap": {"block_bars": int(spec["block_bars"]),
                      "n_repeat": int(spec["n_repeat"]), "seed": int(spec["seed"]),
                      "implementation": spec["reference_impl"]},
        "arrays": {"path": paths.rel(cache_files.arrays), "sha256": arrays_sha256,
                   "corr_boot_shape": list(corr_boot.shape),
                   "date_index_shape": list(date_index.shape),
                   "corr_boot_dtype": str(corr_boot.dtype),
                   "date_index_dtype": str(date_index.dtype)},
        "checks": checks,
        "status": status,
        "cache_reused": False,
        "environment": environment,
    }
    schema_errors = config_mod.validate_ari_data_manifest(manifest)
    if schema_errors:
        raise AriDataCacheError("ARI-data manifest invalid: " + "; ".join(schema_errors))
    cache.save_json(cache_files.manifest, manifest)
    return AriDataCacheResult(status, cache_files, manifest, False)
