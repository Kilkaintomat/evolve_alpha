"""Synthetic tests for S2 universe-independent preprocessing and window contracts.

Purpose: verify date isolation, exp33 normalization and C-order flattening.
Inputs:  small in-memory pandas frames only; no project parquet is read here.
Outputs: pytest assertions for clasters.data.
Plan:    clasters_research/AGENT_PLAN.md, S2.
"""
from __future__ import annotations

import copy

import numpy as np
import pandas as pd
import pytest

from clasters import data


def _small_window_config(cfg: dict) -> dict:
    small = copy.deepcopy(cfg)
    dates = pd.date_range("2020-01-01", periods=6, freq="D")
    fit = dates[:3]
    small["windows"] = {
        "fit": {
            "start": "2020-01-01", "end": "2020-01-04",
            "expected_bars": 3, "tail_trim_bars": 1,
            "dates_sha256": data.dates_sha256(fit),
        },
        "val": {
            "start": "2020-01-05", "end": "2020-01-06",
            "expected_book_bars": 2, "expected_rankic_bars": 1,
        },
        "forbidden": {"test_holdout_from": "2025-01-01"},
        "no_overlap_rule": "max(fit_dates) < min(val_book_dates)",
    }
    return small


def test_derive_windows_and_tail_trim(cfg):
    dates = pd.date_range("2020-01-01", periods=6, freq="D")
    columns = pd.Index(["AAA", "BBB"], name="secid")
    windows = data.derive_windows(dates, columns, _small_window_config(cfg))
    assert list(windows.fit_dates) == list(dates[:3])
    assert list(windows.val_book_dates) == list(dates[4:])
    assert list(windows.val_rankic_dates) == [dates[4]]
    assert windows.fit_dates.max() < windows.val_book_dates.min()


def test_derive_windows_rejects_2025(cfg):
    dates = pd.DatetimeIndex([pd.Timestamp("2020-01-01"), pd.Timestamp("2025-01-02")])
    with pytest.raises(data.DataContractError, match="запрещённые даты"):
        data.derive_windows(dates, pd.Index(["AAA"]), _small_window_config(cfg))


def test_xs_zscore_constant_bar_becomes_zero():
    wide = pd.DataFrame([[5.0, 5.0, 5.0], [1.0, 2.0, 3.0]])
    result = data.xs_zscore(wide)
    assert np.array_equal(result.iloc[0].to_numpy(), np.zeros(3))
    assert result.iloc[1].mean() == pytest.approx(0.0)
    assert result.iloc[1].std(ddof=1) == pytest.approx(1.0)


def test_winsorize_median_mad():
    wide = pd.DataFrame([[0.0, 1.0, 2.0, 100.0]])
    result = data.xs_winsorize(wide, n_mad=3.0)
    # median=1.5, MAD=1.0 -> upper=4.5
    assert result.iloc[0].tolist() == [0.0, 1.0, 2.0, 4.5]


def test_flatten_is_begin_then_secid(cfg):
    dates = pd.date_range("2020-01-01", periods=6, freq="D")
    columns = pd.Index(["AAA", "BBB", "CCC"], name="secid")
    windows = data.derive_windows(dates, columns, _small_window_config(cfg))
    wide = pd.DataFrame(
        np.arange(18, dtype=float).reshape(6, 3), index=dates, columns=columns,
    )
    normalized = data.xs_zscore(wide.loc[windows.fit_dates, columns]).to_numpy()
    assert np.array_equal(data.flatten_fit(wide, windows), normalized.ravel(order="C"))


def test_fid_hash_preserves_declared_order():
    assert data.sha256_json_list(("a", "b")) == data.sha256_json_list(("a", "b"))
    assert data.sha256_json_list(("a", "b")) != data.sha256_json_list(("b", "a"))
