from __future__ import annotations

import numpy as np
import pandas as pd

from factor_research import exp_stats
from clasters import s7_composite, s7_rankic


def test_daily_rankic_matches_manual_spearman():
    dates = pd.date_range("2023-01-01", periods=1)
    columns = list("abcdef")
    score = pd.DataFrame([[1, 2, 3, 4, 5, 6]], index=dates, columns=columns)
    target = pd.DataFrame([[1, 3, 2, 6, 5, 4]], index=dates, columns=columns)
    actual = s7_rankic.daily_rankic(score, target, dates)
    expected = score.iloc[0].corr(target.iloc[0], method="spearman")
    assert actual.loc[0, "rankic"] == expected
    assert actual.loc[0, "n_names"] == 6


def test_bootstrap_indices_are_deterministic():
    first = s7_rankic.shared_block_indices(30, block=5, n_boot=20, seed=34001)
    second = s7_rankic.shared_block_indices(30, block=5, n_boot=20, seed=34001)
    assert np.array_equal(first, second)


def test_paired_bootstrap_uses_supplied_common_indices():
    left = np.arange(12, dtype=float)
    right = left / 2
    idx = s7_rankic.shared_block_indices(12, block=3, n_boot=40, seed=7)
    actual = s7_rankic.paired_bootstrap_difference(left, right, idx)
    expected = exp_stats.block_bootstrap_mean(left - right, idx)
    assert actual["rankic_diff_ci_lo"] == expected["ci95_low"]
    assert actual["rankic_diff_ci_hi"] == expected["ci95_high"]


def test_incomplete_rankic_is_blocked_with_reason():
    dates = pd.date_range("2023-01-01", periods=2)
    columns = list("abcdef")
    score = pd.DataFrame(np.arange(12).reshape(2, 6), index=dates, columns=columns)
    target = score.astype(float)
    target.loc[dates[1], "a"] = np.nan  # five valid names => frozen daily function returns NaN
    idx = s7_rankic.shared_block_indices(2, block=2, n_boot=4, seed=1)
    result = s7_rankic.evaluate_rankic(score, target, dates, idx, expected_bars=2)
    assert result.status == "BLOCKED"
    assert result.na_reason == "insufficient_bars"
    assert result.n_bars_rankic == 1


def test_structure_correlation_reads_fit_only():
    dates = pd.date_range("2022-12-30", periods=4)
    columns = ["x", "y", "z"]
    fit = dates[:2]
    a = pd.DataFrame([[1, 2, 3], [3, 1, 2], [8, 8, 8], [9, 9, 9]],
                     index=dates, columns=columns, dtype=float)
    b = pd.DataFrame([[3, 1, 2], [1, 3, 2], [7, 7, 7], [6, 6, 6]],
                     index=dates, columns=columns, dtype=float)
    membership = pd.DataFrame([
        (0, 1, "a", 1, True, True), (1, 1, "b", 1, True, True),
    ], columns=["cluster_id", "cluster_size", "fid", "sign_fit", "is_medoid", "is_best_fit"])
    first = s7_composite.output_feature_correlation(
        {"a": a, "b": b}, membership, "medoid", fit_dates=fit,
    )
    a.loc[dates[2]:] = [[100, -50, 0], [-20, 70, 1]]
    b.loc[dates[2]:] = [[-3, 90, 2], [44, 1, -8]]
    second = s7_composite.output_feature_correlation(
        {"a": a, "b": b}, membership, "medoid", fit_dates=fit,
    )
    assert np.array_equal(first, second)


def test_duplicate_and_metric_tie_are_separate():
    dates = pd.date_range("2023-01-01", periods=1)
    a = pd.DataFrame([[1.0, 2.0]], index=dates)
    b = a.copy()
    c = pd.DataFrame([[2.0, 1.0]], index=dates)
    duplicates = s7_rankic.compare_composites({"b": b, "c": c, "a": a})
    assert duplicates == {"a": None, "b": "a", "c": None}
    assert s7_rankic.metric_tie(0.1, 0.1 + 5e-13)



def _grid(values: list[list[float]]) -> pd.DataFrame:
    dates = pd.date_range("2023-01-01", periods=len(values))
    return pd.DataFrame(values, index=dates, columns=list("abcd"))


def test_rank_order_parity_ignores_one_ulp_tie_flips():
    """Амендмент П-1: разница в один ulp не должна стоить целого дня паритета."""
    left = _grid([[1.0, 2.0, 2.0, 3.0]])
    right = _grid([[1.0, 2.0, float(np.nextafter(2.0, 3.0)), 3.0]])
    assert not left.rank(axis=1).equals(right.rank(axis=1))
    assert s7_rankic.rank_order_parity(left, right, tol=1e-12) == 1.0


def test_rank_order_parity_still_catches_a_real_reordering():
    left = _grid([[1.0, 2.0, 3.0, 4.0], [1.0, 2.0, 3.0, 4.0]])
    right = _grid([[1.0, 2.0, 3.0, 4.0], [1.0, 3.0, 2.0, 4.0]])
    assert s7_rankic.rank_order_parity(left, right, tol=1e-12) == 0.5


def test_rank_order_parity_requires_a_positive_lattice_step():
    grid = _grid([[1.0, 2.0, 3.0, 4.0]])
    for bad in (0.0, -1e-12):
        try:
            s7_rankic.rank_order_parity(grid, grid, tol=bad)
        except s7_rankic.S7RankICError:
            continue
        raise AssertionError(f"tol={bad} must be rejected")
