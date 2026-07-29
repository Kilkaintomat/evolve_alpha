"""--no-cluster flag of run_stage3.py (POST-02: library selection without clustering).

The flag bypasses pool.cluster_library: every stage-2-admitted candidate becomes
its own cluster, ordered by the V1 criterion and capped at --max-lib. Admission
gates, AST/value dedup and the stage-2 multiplicity counters (n_trials_dsr, PBO
medoids) remain untouched upstream (audit 2026-07-17 action item 3). The default
(clustering) path must stay byte-identical (threat T-05-15).
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load_run_stage3():
    spec = importlib.util.spec_from_file_location(
        "run_stage3_under_test", ROOT / "scripts" / "run_stage3.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_no_cluster_library_semantics():
    mod = _load_run_stage3()
    series = {"a": np.ones(5), "b": np.ones(5), "c": np.ones(5), "d": np.ones(5)}
    scores = {"a": 1.0, "b": 3.0, "c": 2.0}          # d missing -> ranks last
    reps, assign = mod._no_cluster_library(series, scores, max_lib=2)
    # reps: all ids ordered by score desc, truncated at max_lib
    assert reps == ["b", "c"]
    # every candidate is its own cluster (identity, covers ALL series ids)
    assert assign == {"b": 1, "c": 2, "a": 3, "d": 4}
    assert len(set(assign.values())) == len(assign)


def test_no_cluster_library_no_cap():
    mod = _load_run_stage3()
    series = {f"f{i}": np.ones(3) for i in range(5)}
    scores = {f"f{i}": float(i) for i in range(5)}
    reps, assign = mod._no_cluster_library(series, scores, max_lib=100)
    assert reps == ["f4", "f3", "f2", "f1", "f0"]
    assert len(assign) == 5


def test_help_shows_library_modes():
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    out = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_stage3.py"), "--help"],
        capture_output=True, text=True, env=env, timeout=600)
    assert out.returncode == 0, out.stderr[-500:]
    assert "--library" in out.stdout
    assert "clustered" in out.stdout


def test_library_defaults_to_all_admitted():
    """Умолчание с 2026-07-29: в смесь идут все допущенные факторы, без представителей."""
    mod = _load_run_stage3()
    ap = mod.argparse.ArgumentParser()
    # парсер собирается внутри main(); проверяем через --help разобранное значение
    import subprocess as sp
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    out = sp.run([sys.executable, str(ROOT / "scripts" / "run_stage3.py"), "--help"],
                 capture_output=True, text=True, env=env, timeout=600)
    assert "default: all" in out.stdout or "'all'" in out.stdout


def test_crowding_report_counts_families():
    """Кластеры больше не отбрасывают факторы, но скученность обязана быть измерена."""
    mod = _load_run_stage3()
    rng = np.random.default_rng(0)
    base = rng.normal(size=400)
    series = {f"dup{i}": base + 0.01 * rng.normal(size=400) for i in range(4)}
    series["uniq"] = rng.normal(size=400)
    rep = mod._crowding_report(series, corr_cut=0.70)
    assert rep["n_factors"] == 5
    assert rep["n_families"] == 2
    assert rep["largest_family"] == 4
    assert rep["largest_share"] == 0.8


def test_default_cluster_path_preserved():
    """The pool.cluster_library call survives verbatim in the default branch."""
    src = (ROOT / "scripts" / "run_stage3.py").read_text()
    assert "pool.cluster_library(series, tstats," in src
    assert "--no-cluster" in src


def test_alpha_helper_dir_override(monkeypatch, tmp_path):
    """ALPHA_HELPER_DIR resolves `from helper import *` against the contour
    snapshot (exp_15/16 archives use seed_pools re-exports like SLOPE_T that
    the base src/alpha_factors/helper.py does not carry)."""
    helper_dir = tmp_path / "problem_snapshot"
    helper_dir.mkdir()
    saved = list(sys.path)
    try:
        monkeypatch.setenv("ALPHA_HELPER_DIR", str(helper_dir))
        _load_run_stage3()
        assert sys.path[0] == str(helper_dir)
    finally:
        sys.path[:] = saved
    # run_stage2.py carries the same seam (textual guard: same env, same order)
    src2 = (ROOT / "scripts" / "run_stage2.py").read_text()
    assert "ALPHA_HELPER_DIR" in src2
