"""Synthetic tests for the shared S2 sign-invariant Euclidean geometry.

Purpose: verify matrix extraction, D_abs/K_abs, eigencoordinates and diagnostics.
Inputs:  small in-memory float64 matrices only.
Outputs: pytest assertions for clasters.geometry and clasters.s2 status logic.
Plan:    clasters_research/AGENT_PLAN.md, sections 3.4, 5 and S2.
"""
from __future__ import annotations

import copy
import importlib.util

import numpy as np
import pytest

from clasters import cache, config as config_mod, data, geometry, paths, s2


def _universe() -> data.Universe:
    return data.Universe(
        base_fids=("a", "b", "c", "d"),
        strong_fids=("a", "c", "d"),
        wide_checksums={fid: fid * 64 for fid in ("a", "b", "c", "d")},
        wides_manifest_sha256="1" * 64,
        base_fids_sha256="2" * 64,
        strong_fids_sha256="3" * 64,
        library_fingerprint="4" * 64,
        wide_files_verified=True,
    )


def _values() -> np.ndarray:
    return np.asarray([
        [-2.0, -1.0, 0.0, 1.0, 2.0, 0.5],
        [2.0, 0.0, -1.0, 1.0, -2.0, 0.25],
        [0.0, 1.0, 2.0, -2.0, -1.0, 0.75],
        [1.0, -2.0, 1.0, -1.0, 2.0, -0.5],
    ], dtype=np.float64)


def _geometry_cfg(cfg: dict, values: np.ndarray) -> dict:
    local = copy.deepcopy(cfg)
    corr = np.corrcoef(values)
    local["reference_controls"]["full_k347_structure"].update(
        geometry.structural_summary(corr)
    )
    return local


def test_strong_corr_is_ordered_submatrix(cfg):
    values = _values()
    built = geometry.build(values, _universe(), _geometry_cfg(cfg, values))
    expected = np.corrcoef(values)[np.ix_([0, 2, 3], [0, 2, 3])]
    assert np.allclose(built.corr, expected)
    assert np.allclose(built.d_abs, 1.0 - np.abs(expected))
    assert np.allclose(built.k_abs, expected ** 2)


def test_embedding_reconstructs_sign_invariant_distance(cfg):
    values = _values()
    built = geometry.build(values, _universe(), _geometry_cfg(cfg, values))
    assert built.embedding.shape[0] == 3
    assert geometry.distance_identity_max_abs_delta(built) < 1e-10


def test_kernel_is_invariant_to_factor_sign(cfg):
    values = _values()
    first = geometry.build(values, _universe(), _geometry_cfg(cfg, values))
    flipped = values.copy()
    flipped[0] *= -1.0
    second = geometry.build(flipped, _universe(), _geometry_cfg(cfg, flipped))
    assert np.allclose(first.k_abs, second.k_abs)
    assert np.allclose(first.d_abs, second.d_abs)


def test_structural_control_has_zero_relative_delta(cfg):
    values = _values()
    built = geometry.build(values, _universe(), _geometry_cfg(cfg, values))
    assert built.diagnostics["base_structure_max_relative_delta"] == pytest.approx(0.0)


def test_cache_key_is_stable_and_input_sensitive(cfg):
    universe = _universe()
    first = cache.cache_key(cfg, universe)
    second = cache.cache_key(cfg, universe)
    changed = data.Universe(**{**universe.__dict__, "strong_fids_sha256": "9" * 64})
    assert first == second
    assert first != cache.cache_key(cfg, changed)
    assert len(first) == 24


def test_worst_check_status_wins():
    checks = [
        {"status": "PASS"},
        {"status": "WARN"},
        {"status": "BLOCKED"},
    ]
    assert s2.overall_status(checks) == "BLOCKED"
    assert s2.overall_status([]) == "BLOCKED"


def test_geometry_manifest_schema_registered():
    assert "geometry_manifest" in config_mod.SCHEMAS
    assert config_mod.validate_geometry_manifest({}), "empty S2 manifest must be rejected"


def test_preflight_cli_is_registered(cfg):
    spec = importlib.util.spec_from_file_location("clasters_run_s2", paths.RUN_PY)
    run_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_module)
    args = run_module.build_parser(cfg["axes"]).parse_args(["preflight"])
    assert args.command == "preflight"
    assert args.force_rebuild is False
    assert args.skip_wide_hashes is False
