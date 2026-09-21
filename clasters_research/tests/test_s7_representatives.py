from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from clasters import s7_representatives as reps


def _stats(fids, qualities=None, signs=None):
    qualities = qualities or [1.0] * len(fids)
    signs = signs or [1.0] * len(fids)
    return pd.DataFrame({"fid": fids, "abs_icir": qualities, "sign_fit": signs})


def test_medoid_tie_breaks_by_smaller_fid():
    fids = ("b", "a", "c")
    labels = np.array([0, 0, 0])
    distance = np.ones((3, 3), dtype=np.float64) - np.eye(3, dtype=np.float64)
    selected = reps.select_representatives(labels, fids, distance, _stats(fids))
    assert selected.medoid == ("a",)


def test_best_fit_maximises_fit_quality_then_smaller_fid():
    fids = ("c", "b", "a")
    labels = np.array([0, 0, 0])
    distance = np.zeros((3, 3), dtype=np.float64)
    selected = reps.select_representatives(
        labels, fids, distance, _stats(fids, [0.1, 0.8, 0.8]),
    )
    assert selected.best_fit == ("a",)


def test_best_fit_api_has_no_val_input():
    assert "val" not in reps.select_representatives.__annotations__
    assert "val" not in reps.build_cluster_membership.__annotations__


def test_membership_is_stably_sorted_and_enriched():
    fids = ("d", "a", "c", "b")
    labels = np.array([1, 0, 1, 0])
    distance = np.array([
        [0, .7, .2, .8], [.7, 0, .9, .3], [.2, .9, 0, .6], [.8, .3, .6, 0],
    ], dtype=np.float64)
    frame = reps.build_cluster_membership(
        labels, fids, distance, _stats(fids, [1, 4, 3, 2], [1, -1, 1, -1]),
        run_id="r", algorithm="average", k=2,
    )
    assert list(zip(frame.cluster_id, frame.fid)) == [(0, "a"), (0, "b"), (1, "c"), (1, "d")]
    assert frame.groupby("cluster_id").is_medoid.sum().eq(1).all()
    assert frame.groupby("cluster_id").is_best_fit.sum().eq(1).all()
    assert frame.cluster_size.tolist() == [2, 2, 2, 2]


def test_factor_stats_requires_finite_347_and_binary_signs(cfg):
    frame = _stats([f"f{i}" for i in range(347)])
    assert len(reps.validate_factor_stats(frame, expected_n=347)) == 347
    frame.loc[0, "sign_fit"] = 0
    with pytest.raises(reps.S7RepresentativeError, match="-1/\\+1"):
        reps.validate_factor_stats(frame, expected_n=347)

