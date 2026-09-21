from __future__ import annotations

import numpy as np
import pandas as pd

from clasters import s7_composite as comp


DATES = pd.date_range("2023-01-01", periods=2)
SECIDS = pd.Index(["x", "y"])


def _frame(a, b, c, d):
    return pd.DataFrame([[a, b], [c, d]], index=DATES, columns=SECIDS, dtype=np.float64)


def _membership(rows):
    return pd.DataFrame(rows, columns=[
        "cluster_id", "cluster_size", "fid", "sign_fit", "is_medoid", "is_best_fit",
    ])


def test_unequal_cluster_sizes_do_not_change_cluster_weight():
    ranks = {"a": _frame(1, 1, 1, 1), "b": _frame(2, 2, 2, 2),
             "c": _frame(4, 4, 4, 4)}
    membership = _membership([
        (0, 1, "a", 1, True, True),
        (1, 2, "b", 1, True, True), (1, 2, "c", 1, False, False),
    ])
    actual = comp.build_composite(ranks, membership, "cluster_mean")
    # one half from cluster a, one half from mean(b,c): .5*1 + .5*3
    assert np.array_equal(actual.to_numpy(), np.full((2, 2), 2.0))


def test_negative_sign_is_applied():
    ranks = {"a": _frame(2, 2, 2, 2), "b": _frame(1, 1, 1, 1)}
    membership = _membership([
        (0, 1, "a", -1, True, True), (1, 1, "b", 1, True, True),
    ])
    actual = comp.build_composite(ranks, membership, "medoid")
    assert np.array_equal(actual.to_numpy(), np.full((2, 2), -0.5))


def test_missing_policy_is_add_fill_zero_then_final_fill_zero():
    ranks = {"a": _frame(np.nan, 2, np.nan, 2), "b": _frame(4, np.nan, np.nan, 4)}
    membership = _membership([
        (0, 1, "a", 1, True, True), (1, 1, "b", 1, True, True),
    ])
    actual = comp.build_composite(ranks, membership, "medoid")
    assert np.array_equal(actual.to_numpy(), np.array([[2, 1], [0, 3]], dtype=np.float64))


def test_k_equals_n_all_representatives_give_same_composite():
    ranks = {"a": _frame(1, 2, 3, 4), "b": _frame(4, 3, 2, 1)}
    membership = _membership([
        (0, 1, "a", -1, True, True), (1, 1, "b", 1, True, True),
    ])
    scores = [comp.build_composite(ranks, membership, name)
              for name in ("medoid", "best_fit", "cluster_mean")]
    assert all(scores[0].equals(score) for score in scores[1:])


def test_hash_is_stable_under_axis_order_and_sensitive_to_axes():
    score = _frame(1, 2, 3, 4)
    permuted = score.iloc[::-1, ::-1]
    assert comp.composite_score_sha256(score) == comp.composite_score_sha256(permuted)
    renamed = score.rename(columns={"x": "z"})
    assert comp.composite_score_sha256(score) != comp.composite_score_sha256(renamed)


def test_validate_exact_score_grid_and_dtype():
    score = _frame(1, 2, 3, 4)
    assert comp.validate_score_grid(
        score, dates=DATES, secids=SECIDS, expected_bars=2, expected_secids=2,
    ) is score

