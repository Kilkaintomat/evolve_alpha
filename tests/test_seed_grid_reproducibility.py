from pathlib import Path
import json
import random
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from foundation.behavior_axes import AXES, to_uniform, reachable_cells
from foundation.seed_grid import calibrate, fixed_grid, grid_limits, save_grid, fingerprint
from alpha_runtime.reproducibility import initialize_random, save_random, check_resources

ROOT = Path(__file__).resolve().parents[1]


def records(n):
    rng = np.random.default_rng(7)
    return [{"seed": f"seed_{i:03}.py", "eligible": True, "raw": [float(i + 1), i / max(1, n), .1 + i / (2 * max(1, n))],
             "sketch": rng.normal(size=512)} for i in range(n)]


def test_small_pool_uses_reference_bounds_and_does_not_collapse_dimensions():
    for count in (1, 3, 7):
        grid = calibrate(records(count), [8, 10, 6])
        assert grid["fallback"] and grid["effective_seeds"] == count
        assert all(n >= 2 for n in grid["resolutions"])
        assert np.prod(grid["resolutions"]) <= max(8, 2 * count)
        assert reachable_cells(grid["resolutions"], grid) == np.prod(grid["resolutions"])


def test_near_duplicates_do_not_change_grid_or_reference_distribution():
    original = records(20)
    copy = [{**r, "seed": r["seed"] + "_copy", "raw": [x + 1e-5 for x in r["raw"]],
             "sketch": r["sketch"] * 12 + .4} for r in original]
    first, second = calibrate(original, [8, 10, 6]), calibrate(original + copy, [8, 10, 6])
    assert first["resolutions"] == second["resolutions"]
    for key in ("effective_seeds", "f1", "f2_marginal", "f3", "f2_given_1"):
        assert first[key] == second[key]
    assert sum(map(len, second["representative_groups"].values())) == 20


def test_outliers_bounded_and_cells_match_actual_engine(tmp_path):
    source = records(40)
    source[-1]["raw"][0] = 1e12
    grid = calibrate(source, [8, 10, 6])
    assert not grid["fallback"] and max(grid["f1"]) < 1e12
    from gigaevo.config.helpers import build_behavior_space
    space = build_behavior_space(list(AXES), grid["bounds"], grid["resolutions"], ["linear"] * 3)
    # New mutations far outside the original pool remain bounded; no archive reindex.
    for sign in (-1, 1):
        values = to_uniform(dict.fromkeys(AXES, sign * 1e100), grid)
        assert all(0 < v < 1 for v in values.values())
    from gigaevo.evolution.strategies.models import LinearBinning
    for placed in grid["seed_placements"]:
        expected = [LinearBinning(min_val=0, max_val=1, num_bins=n).get_index(v)
                    for n, v in zip(grid["resolutions"], placed["u"])]
        assert placed["cell"] == expected
    path = tmp_path / "grid.json"
    save_grid(path, grid)
    assert fingerprint(path)["resolutions"] == grid["resolutions"]
    assert grid == calibrate(list(reversed(source)), [8, 10, 6])


@pytest.mark.parametrize("limits", [[0, 2, 2], [True, 2, 3], [100, 100, 100], [1, 2], [2., 2, 2]])
def test_invalid_grid_rejected(limits):
    with pytest.raises(ValueError):
        grid_limits(limits)


def test_no_valid_seeds_and_fixed_manual_grid():
    with pytest.raises(ValueError, match="no eligible"):
        calibrate([{"seed": "bad", "eligible": False}], [8, 10, 6])
    grid = fixed_grid([3, 4, 5])
    assert grid["resolutions"] == [3, 4, 5] and grid["frozen"]


def test_random_state_roundtrip(tmp_path):
    state = tmp_path / "random.json"
    initialize_random(123)
    random.random(); np.random.random(3)
    save_random(123, state)
    expected = [random.random(), *np.random.random(4)]
    initialize_random(123, state, resume=True)
    assert expected == [random.random(), *np.random.random(4)]
    with pytest.raises(ValueError, match="differs"):
        initialize_random(124, state, resume=True)


def test_resource_errors_are_actionable(monkeypatch, tmp_path):
    monkeypatch.setattr("alpha_runtime.reproducibility.resources", lambda _: {"free_disk_bytes": 1, "available_memory_bytes": 10**9})
    with pytest.raises(ValueError, match="free disk"):
        check_resources(tmp_path)
    monkeypatch.setattr("alpha_runtime.reproducibility.resources", lambda _: {"free_disk_bytes": 10**9, "available_memory_bytes": 1})
    with pytest.raises(ValueError, match="--dags"):
        check_resources(tmp_path)


def test_new_cli_overrides_and_missing_value():
    result = subprocess.run(["bash", "scripts/run_alpha.sh", "--config", "configs/demo.yaml",
                             "--panel-dir", "data/panel_iss_last", "--name", "100002",
                             "--grid-mode", "seeds", "--archive-grid", "3,4,5", "--random-seed", "17",
                             "--checkpoint-seconds", "30", "--dry-run"], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "grid_mode=seeds" in result.stdout and "random_seed=17" in result.stdout
    assert "island_max_size=60" in result.stdout and "scripts/run_engine.py" in result.stdout
    missing = subprocess.run(["bash", "scripts/run_alpha.sh", "--name"], cwd=ROOT, capture_output=True, text=True, timeout=5)
    assert missing.returncode != 0 and "требуется значение" in missing.stderr


def test_resume_rejects_seed_change_before_touching_archive(tmp_path, monkeypatch):
    # Check the additional invariant together with the existing content guards.
    import check_resume
    import panel_fingerprint
    import foundation.panel_contract
    monkeypatch.setattr(panel_fingerprint, "run_stamp", lambda *args: {"panel": {"digest": "x", "unit_contract": {}}, "evaluation_contract": {}})
    monkeypatch.setattr(foundation.panel_contract, "verify_certificate", lambda *args, **kwargs: {})
    meta = tmp_path / "run_meta.json"
    meta.write_text(json.dumps({"random_seed": 41, "panel": {"digest": "x", "unit_contract": {}}, "evaluation_contract": {}}))
    monkeypatch.setenv("ALPHA_RANDOM_SEED", "42")
    with pytest.raises(ValueError, match="random seed changed"):
        check_resume.check(meta, tmp_path, "examples")
