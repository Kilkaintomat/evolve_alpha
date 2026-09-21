"""User-invoked S2 preflight: inputs, windows, fingerprints and geometry cache.

Purpose: orchestrate the only full base/strong data pass before clustering begins.
Inputs:  frozen config and read-only exp_22/exp33 artifacts.
Outputs: guarded NPZ geometry cache, manifest and PASS/WARN/BLOCKED check report.
Plan:    clasters_research/AGENT_PLAN.md, sections 5, 6 and S2.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np

from . import cache, config as config_mod, data, geometry, manifest as manifest_mod, paths


STATUS_ORDER = {"PASS": 0, "WARN": 1, "BLOCKED": 2}
S2_CHECK_NAMES = (
    "environment", "strong_subset", "wide_checksums", "fit_window",
    "fit_val_no_overlap", "corr_finite", "corr_symmetry", "corr_diag",
    "embedding_negative_mass", "embedding_row_norm", "struct_control_exp33",
    "embedding_distance_identity",
)


@dataclass(frozen=True)
class PreflightResult:
    """Result returned to the CLI after the user runs S2 preflight."""

    status: str
    cache_files: cache.CacheFiles
    manifest: dict[str, Any]
    from_cache: bool


def validate_process_environment(cfg: dict[str, Any]) -> None:
    """Fail before heavy I/O when execution or data-selection state is wrong."""
    bad_threads = {
        name: os.environ.get(name)
        for name in paths.THREAD_VARS
        if os.environ.get(name) != str(cfg["environment"]["threads"][name])
    }
    if bad_threads:
        raise data.DataContractError(
            f"thread variables must be 1; source env.sh first: {bad_threads}"
        )
    expected_venv = paths.guard_write(
        paths.REPO_ROOT / cfg["environment"]["venv"]["path"]
    )
    prefix = Path(sys.prefix).resolve()
    if prefix != expected_venv:
        raise data.DataContractError(
            f"preflight must use isolated venv {paths.rel(expected_venv)}; "
            f"current sys.prefix is {prefix} (build/activate the frozen venv first)"
        )
    alpha = cfg["environment"]["alpha_vars"]
    actual_partition = os.environ.get("ALPHA_PARTITION")
    if actual_partition != alpha["ALPHA_PARTITION"]:
        raise data.DataContractError(
            f"ALPHA_PARTITION={actual_partition!r}, ожидалось "
            f"{alpha['ALPHA_PARTITION']!r}; source env.sh before computation"
        )
    actual_panel = os.environ.get("ALPHA_PANEL_DIR")
    expected_panel = paths.repo_input(alpha["ALPHA_PANEL_DIR"])
    if actual_panel is None:
        raise data.DataContractError(
            "ALPHA_PANEL_DIR не задан; source env.sh before computation"
        )
    actual_panel_path = Path(actual_panel).expanduser()
    if not actual_panel_path.is_absolute():
        actual_panel_path = paths.REPO_ROOT / actual_panel_path
    if actual_panel_path.resolve() != expected_panel:
        raise data.DataContractError(
            f"ALPHA_PANEL_DIR={actual_panel_path.resolve()}, ожидалось {expected_panel}; "
            "source env.sh before computation"
        )


def _check(name: str, status: str, observed: Any, expected: Any,
           detail: str) -> dict[str, Any]:
    if status not in STATUS_ORDER:
        raise ValueError(f"неизвестный статус {status!r}")
    return {"name": name, "status": status, "observed": observed,
            "expected": expected, "detail": detail}


def _numeric_check(name: str, observed: float, pass_limit: float,
                   warn_limit: float | None, detail: str) -> dict[str, Any]:
    if observed <= pass_limit:
        status = "PASS"
    elif warn_limit is not None and observed <= warn_limit:
        status = "WARN"
    else:
        status = "BLOCKED"
    return _check(name, status, observed,
                  {"pass_max": pass_limit, "warn_max": warn_limit}, detail)


def _limit(spec: dict[str, Any], *, fallback: float | None = None) -> float | None:
    for key in ("value_at_frozen_n", "value"):
        if key in spec:
            return float(spec[key])
    return fallback


def evaluate_checks(cfg: dict[str, Any], universe: data.Universe,
                    windows: data.Windows, built: geometry.Geometry) -> list[dict[str, Any]]:
    """Apply only pre-registered S2 thresholds; never tune from observed values."""
    specs = cfg["checks"]
    diagnostics = built.diagnostics
    checks: list[dict[str, Any]] = []

    checks.append(_check(
        "environment", "PASS",
        {"sys_prefix": str(Path(sys.prefix).resolve()),
         "threads": {name: os.environ.get(name) for name in paths.THREAD_VARS},
         "alpha_vars": {name: os.environ.get(name)
                        for name in cfg["environment"]["alpha_vars"]}},
        {"venv": cfg["environment"]["venv"]["path"], "threads": "all 1",
         "alpha_vars": cfg["environment"]["alpha_vars"]},
        "isolated interpreter, single-thread BLAS/OpenMP and data-selection variables "
        "were checked before data I/O",
    ))
    checks.append(_check(
        "strong_subset", "PASS", True,
        "347 published base fid and fingerprint; 263 unique strong fid; "
        "strong ⊂ base; report == selected_strong; every wide exists",
        "load_universe completed all blocking membership and fingerprint checks",
    ))
    checks.append(_check(
        "wide_checksums", "PASS" if universe.wide_files_verified else "WARN",
        universe.wide_files_verified, True,
        "all archived parquet SHA-256 values match wides.sha256" if universe.wide_files_verified
        else "file hashes were not verified in this invocation",
    ))
    checks.append(_check(
        "fit_window", "PASS", {"n_bars": len(windows.fit_dates),
                                  "dates_sha256": windows.fit_dates_sha256},
        {"n_bars": cfg["windows"]["fit"]["expected_bars"],
         "dates_sha256": cfg["windows"]["fit"]["dates_sha256"]},
        "derive_windows rejects mismatched counts/hash and any 2025+ date",
    ))
    checks.append(_check(
        "fit_val_no_overlap", "PASS", True, True,
        f"FIT ends {windows.fit_dates.max().date()}, VAL starts "
        f"{windows.val_book_dates.min().date()}",
    ))
    checks.append(_check(
        "corr_finite", "PASS" if diagnostics["corr_finite"] else "BLOCKED",
        diagnostics["corr_finite"], True, "strong corr must contain only finite float64",
    ))

    for name, observed_key in (
        ("corr_symmetry", "corr_symmetry_max_abs_delta"),
        ("corr_diag", "corr_diag_max_abs_delta"),
        ("embedding_negative_mass", "embedding_negative_mass_fraction"),
        ("embedding_row_norm", "embedding_row_norm_max_abs_delta"),
    ):
        spec = specs[name]
        checks.append(_numeric_check(
            name,
            float(diagnostics[observed_key]),
            float(_limit(spec["pass"], fallback=0.0)),
            _limit(spec["warn"]) if spec.get("warn") is not None else None,
            str(spec["statistic"]),
        ))

    struct_limit = float(cfg["tolerances"]["struct_control_rel_tol"])
    checks.append(_numeric_check(
        "struct_control_exp33",
        float(diagnostics["base_structure_max_relative_delta"]),
        struct_limit,
        None,
        "max relative delta over mean/p90/max abs corr and effective rank on base_K347",
    ))

    identity_delta = geometry.distance_identity_max_abs_delta(built)
    identity_spec = specs["embedding_distance_identity"]
    pass_source = identity_spec["pass"]["inherits_bands_from"].split(".")
    warn_source = identity_spec["warn"]["inherits_bands_from"].split(".")
    if pass_source != ["embedding_row_norm", "pass"] or \
            warn_source != ["embedding_row_norm", "warn"]:
        raise data.DataContractError(
            "embedding_distance_identity должен наследовать полосы embedding_row_norm"
        )
    checks.append(_numeric_check(
        "embedding_distance_identity", identity_delta,
        float(_limit(specs[pass_source[0]][pass_source[1]], fallback=0.0)),
        _limit(specs[warn_source[0]][warn_source[1]]),
        "max | ||E_i-E_j||² - (2-2*corr²) |",
    ))
    emitted = tuple(item["name"] for item in checks)
    if emitted != S2_CHECK_NAMES:
        raise data.DataContractError(
            f"S2 checks расходятся с контрактом: emitted={emitted}, expected={S2_CHECK_NAMES}"
        )
    return checks


def overall_status(checks: list[dict[str, Any]]) -> str:
    """Worst status wins; empty reports are blocked rather than silently passing."""
    if not checks:
        return "BLOCKED"
    return max((str(item["status"]) for item in checks), key=STATUS_ORDER.__getitem__)


def _geometry_from_cache(cache_files: cache.CacheFiles) -> tuple[geometry.Geometry, dict[str, Any]]:
    arrays = cache.load_arrays(cache_files)
    manifest = json.loads(paths.guard_read(cache_files.manifest).read_text(encoding="utf-8"))
    if manifest.get("cache_key") != cache_files.key:
        raise data.DataContractError("cache manifest содержит другой cache_key")
    built = geometry.Geometry(
        base_fids=tuple(str(value) for value in arrays["base_fids"].tolist()),
        strong_fids=tuple(str(value) for value in arrays["strong_fids"].tolist()),
        corr_base=np.asarray(arrays["corr_base"], dtype=np.float64),
        corr=np.asarray(arrays["corr"], dtype=np.float64),
        d_abs=np.asarray(arrays["d_abs"], dtype=np.float64),
        k_abs=np.asarray(arrays["k_abs"], dtype=np.float64),
        embedding=np.asarray(arrays["embedding"], dtype=np.float64),
        eigenvalues=np.asarray(arrays["eigenvalues"], dtype=np.float64),
        kept=np.asarray(arrays["kept"], dtype=bool),
        diagnostics=dict(manifest["geometry"]),
    )
    return built, manifest


def run_preflight(cfg: dict[str, Any], *, force_rebuild: bool = False,
                  verify_wide_files: bool = True,
                  progress: Callable[[str], None] | None = None) -> PreflightResult:
    """Run S2 when explicitly invoked by the user and persist its local artifacts."""
    emit = progress or (lambda _message: None)
    config_errors = config_mod.validate_config(cfg)
    if config_errors:
        raise data.DataContractError("config invalid: " + "; ".join(config_errors))

    paths.apply_runtime_env(create=True)
    validate_process_environment(cfg)
    universe = data.load_universe(
        cfg, verify_wide_files=verify_wide_files, progress=emit,
    )
    windows = data.inspect_windows(cfg, universe)
    environment = manifest_mod.environment_block(heavy=True)
    key = cache.cache_key(cfg, universe, environment)
    cache_files = cache.files(key)
    from_cache = cache.exists(cache_files) and not force_rebuild

    if from_cache:
        emit(f"geometry cache hit: {paths.rel(cache_files.arrays)}")
        built, old_manifest = _geometry_from_cache(cache_files)
        if built.base_fids != universe.base_fids or built.strong_fids != universe.strong_fids:
            raise data.DataContractError("cache factor order differs from current universe")
    else:
        emit("geometry cache miss: loading and normalizing 347 archived wides")
        normalized = data.normalized_base_matrix(cfg, universe, windows, progress=emit)
        emit("building base corr, strong D_abs/K_abs and embedding E")
        built = geometry.build(normalized, universe, cfg)
        del normalized

    checks = evaluate_checks(cfg, universe, windows, built)
    if not from_cache:
        cache.save_arrays(cache_files, built)
    arrays_sha256 = data.sha256_file(cache_files.arrays)
    if from_cache:
        expected_arrays_sha256 = old_manifest.get("arrays", {}).get("sha256")
        if expected_arrays_sha256 != arrays_sha256:
            raise data.DataContractError(
                f"cache NPZ sha256 {arrays_sha256} != manifest {expected_arrays_sha256}"
            )
    manifest = cache.build_manifest(cfg, universe, windows, built, cache_files, checks)
    manifest["created_utc"] = manifest_mod.stamp()
    manifest["arrays"]["sha256"] = arrays_sha256
    manifest["status"] = overall_status(checks)
    manifest["cache_reused"] = from_cache
    manifest["environment"] = environment
    schema_errors = config_mod.validate_geometry_manifest(manifest)
    if schema_errors:
        raise data.DataContractError(
            "geometry manifest invalid: " + "; ".join(schema_errors)
        )

    cache.save_json(cache_files.manifest, manifest)
    cache.save_json(cache_files.checks, {
        "schema_version": "1.0.0",
        "research_id": cfg["research_id"],
        "cache_key": key,
        "status": manifest["status"],
        "checks": checks,
    })
    return PreflightResult(manifest["status"], cache_files, manifest, from_cache)
