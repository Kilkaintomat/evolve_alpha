"""R-11: the row-count invariant of `seed_overfit_analysis.py` is checked once.

`validate_inputs()` used to assert the same thing twice: once as a literal
(`len(arms) == 2300`) and once derived from the constants
(`sum(EXPECTED_K_COUNTS.values()) * 20 * len(STOCHASTIC_MODELS)`). Move the K grid
and the derived copy follows while the literal one starts failing -- and it fails
with a message about 2300 that explains nothing.

`2300` is pre-registered (`research/seed_stability/PLAN.md:31,85`), so the control
itself must stay: the script has to keep refusing an arms table that is not
23 x 20 x 5 rows under the current grid. Only the *duplicate literal* goes. The
fence below therefore states three things at once:

* the surviving check is derived, not literal -- a synthetic contour with a
  deliberately small K grid passes the whole input control (a literal 2300 would
  reject it), and moving `EXPECTED_K_COUNTS` moves the expectation with it;
* the failure message still names both the actual and the expected number, which
  the old second `require` on its own did not do;
* a wrong row count and a duplicated combination are two different failures with
  two different messages -- they used to share one hedging string
  ("неполное или содержит дубликаты") that named neither number.

Tests build their own tiny arms/paths/feature_sets triple, so they neither read
nor rewrite anything under `research/*/RESULTS`. The last test does touch the real
inputs, read-only, and skips when they are absent (`research/` is not in git).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "research" / "seed_stability" / "scripts" / "seed_overfit_analysis.py"

pytestmark = pytest.mark.skipif(
    not SCRIPT.exists(), reason="research/seed_stability is not tracked in git")

# A deliberately small stand-in for the real {"base": 12, "strong": 11} grid: the
# point of the fence is that the control adapts to whatever grid the constants
# describe, so it must be exercised on a grid that is *not* the published one.
SYNTHETIC_K_GRIDS = {"base": [1, 2], "strong": [1]}
SYNTHETIC_K_COUNTS = {"base": 2, "strong": 1}
SEEDS = range(20)


@pytest.fixture
def module():
    """Load the script fresh per test, so monkeypatched globals do not leak."""
    spec = importlib.util.spec_from_file_location("seed_overfit_analysis_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _synthetic_arms(models) -> pd.DataFrame:
    """One row per universe/model/k/seed combination of the synthetic contour.

    Metric values are dyadic rationals so that a yearly mean over identical
    entries reproduces them bit for bit -- check 5 of the input control compares
    the seed-0 rows against the parquet with a 1e-12 tolerance.
    """
    rows = []
    for i, (universe, grid) in enumerate(sorted(SYNTHETIC_K_GRIDS.items())):
        for model in models:
            for k in grid:
                for seed in SEEDS:
                    n = len(rows)
                    v1 = (n % 16) / 256.0
                    v2 = ((n * 3) % 16) / 256.0
                    rows.append({
                        "universe": universe,
                        "model": model,
                        "k": k,
                        "seed": seed,
                        "val_rank_ic": (v1 + v2) / 2,
                        "v1_rank_ic": v1,
                        "v2_rank_ic": v2,
                    })
    assert i >= 0  # both universes present
    return pd.DataFrame(rows)


def _synthetic_paths(arms: pd.DataFrame) -> pd.DataFrame:
    """Daily RankIC paths whose 2023/2024 means equal the seed-0 rows exactly."""
    index = pd.DatetimeIndex(
        pd.date_range("2023-01-02", periods=8).append(pd.date_range("2024-01-02", periods=8)))
    data = {}
    for row in arms.loc[arms["seed"] == 0].itertuples(index=False):
        column = f"{row.universe}|{row.model}|{int(row.k)}"
        data[column] = [float(row.v1_rank_ic)] * 8 + [float(row.v2_rank_ic)] * 8
    return pd.DataFrame(data, index=index)


def _install(module, tmp_path: Path, arms: pd.DataFrame) -> None:
    """Point the script's three input paths at a synthetic triple in tmp_path."""
    arms_path = tmp_path / "seed_arms.csv"
    paths_path = tmp_path / "topk_ic_paths.parquet"
    sets_path = tmp_path / "feature_sets.json"
    arms.to_csv(arms_path, index=False)
    _synthetic_paths(arms).to_parquet(paths_path)
    sets_path.write_text(json.dumps({"universes": {
        u: {"k_grid": grid, "anchor_k": max(grid)} for u, grid in SYNTHETIC_K_GRIDS.items()}}),
        encoding="utf-8")
    module.ARMS_PATH = arms_path
    module.PATHS_PATH = paths_path
    module.FEATURE_SETS_PATH = sets_path
    module.EXPECTED_K_COUNTS = dict(SYNTHETIC_K_COUNTS)


def _expected_rows(module, counts: dict[str, int]) -> int:
    return sum(counts.values()) * 20 * len(module.STOCHASTIC_MODELS)


def test_valid_synthetic_set_passes_the_whole_input_control(module, tmp_path):
    """A correct table under a non-published K grid must pass all five checks.

    This is the test the duplicated literal fails: 3 K-points x 5 models x 20 seeds
    is 300 rows, and a hard-coded `len(arms) == 2300` rejects it.
    """
    arms = _synthetic_arms(module.STOCHASTIC_MODELS)
    assert len(arms) == _expected_rows(module, SYNTHETIC_K_COUNTS) == 300
    _install(module, tmp_path, arms)

    returned_arms, paths, k_grids, hashes = module.validate_inputs()

    assert len(returned_arms) == 300
    assert k_grids == SYNTHETIC_K_GRIDS
    assert set(hashes) == {"seed_arms.csv", "topk_ic_paths.parquet"}
    assert isinstance(paths.index, pd.DatetimeIndex)


def test_wrong_row_count_still_fails_and_names_both_numbers(module, tmp_path):
    """The control must keep rejecting a short table, and say by how much.

    Deleting the literal check without moving the derived one up would leave the
    refusal to the coverage `require`, whose message names no number at all.
    """
    arms = _synthetic_arms(module.STOCHASTIC_MODELS).iloc[:-1]
    _install(module, tmp_path, arms)

    with pytest.raises(RuntimeError) as excinfo:
        module.validate_inputs()

    message = str(excinfo.value)
    assert "299" in message, f"the actual row count is missing from: {message}"
    assert "300" in message, f"the expected row count is missing from: {message}"
    assert "дубликат" not in message, f"missing rows blamed on duplicates: {message}"


def test_expected_row_count_follows_the_constants(module, tmp_path):
    """Widen the K grid and the expectation must widen with it, not stay at 300.

    A re-introduced literal -- 2300 or any other -- names the same number here as
    in the test above; a derived one names 400.
    """
    arms = _synthetic_arms(module.STOCHASTIC_MODELS)
    _install(module, tmp_path, arms)
    module.EXPECTED_K_COUNTS = {"base": 3, "strong": 1}
    assert _expected_rows(module, module.EXPECTED_K_COUNTS) == 400

    with pytest.raises(RuntimeError) as excinfo:
        module.validate_inputs()

    message = str(excinfo.value)
    assert "400" in message, f"the expectation did not follow EXPECTED_K_COUNTS: {message}"


def test_duplicates_are_a_separate_failure_from_the_row_count(module, tmp_path):
    """Right number of rows, one combination twice: that is a duplicate, not a shortfall.

    The two used to share one `require` and one hedging message that named neither
    the actual nor the expected count.
    """
    arms = _synthetic_arms(module.STOCHASTIC_MODELS)
    arms.iloc[-1, arms.columns.get_loc("seed")] = int(arms.iloc[-2]["seed"])
    assert len(arms) == 300
    assert arms.duplicated(["universe", "model", "k", "seed"]).any()
    _install(module, tmp_path, arms)

    with pytest.raises(RuntimeError) as excinfo:
        module.validate_inputs()

    message = str(excinfo.value)
    assert "дубликат" in message, f"a duplicated combination was not named as such: {message}"
    assert "неполн" not in message, (
        f"the duplicate check still hedges about coverage instead of stating the fault: {message}")


def test_source_holds_no_literal_row_count():
    """The regression itself: `2300` written out anywhere in the script.

    Only the source can fence this -- a second `require` that happens to agree
    with the derived one is invisible to every probe above until the grid moves.
    """
    source = SCRIPT.read_text(encoding="utf-8")
    assert "2300" not in source, (
        "the row count 2300 is written out in seed_overfit_analysis.py; derive it from "
        "EXPECTED_K_COUNTS and STOCHASTIC_MODELS instead")


def test_real_inputs_still_pass_the_input_control(module):
    """Read-only end-to-end on the published inputs: 2300 rows must still be accepted."""
    for path in (module.ARMS_PATH, module.PATHS_PATH, module.FEATURE_SETS_PATH):
        if not path.exists():
            pytest.skip(f"published input {path} is not present")

    arms, _, k_grids, _ = module.validate_inputs()

    assert len(arms) == _expected_rows(module, module.EXPECTED_K_COUNTS) == 2300
    assert module.EXPECTED_K_COUNTS == {"base": 12, "strong": 11}
    assert {u: len(g) for u, g in k_grids.items()} == module.EXPECTED_K_COUNTS
