"""Portable YetiRank adapter and progress-display contracts."""
from __future__ import annotations

import io
import os

import numpy as np
import pandas as pd

from clasters.cpcv_yetirank import YETIRANK_PARAMS, _groups, _relevance, thread_count
from clasters.progress import ProgressDisplay


def test_yetirank_groups_are_one_contiguous_group_per_day():
    dates = pd.DatetimeIndex(["2024-01-03", "2024-01-03", "2024-01-04",
                              "2024-01-04", "2024-01-04"], name="begin")
    index = pd.MultiIndex.from_arrays([dates, ["A", "B", "A", "B", "C"]],
                                      names=["begin", "secid"])
    assert _groups(index).tolist() == [0, 0, 1, 1, 1]


def test_yetirank_relevance_is_within_day_percentile_rank():
    dates = pd.DatetimeIndex(["2024-01-03", "2024-01-03", "2024-01-04",
                              "2024-01-04"], name="begin")
    index = pd.MultiIndex.from_arrays([dates, ["A", "B", "A", "B"]],
                                      names=["begin", "secid"])
    target = pd.Series([1.0, 3.0, 9.0, 5.0], index=index)
    np.testing.assert_allclose(_relevance(target), [.5, 1., 1., .5])


def test_non_tty_progress_is_sparse_and_reaches_100_percent():
    stream = io.StringIO()
    display = ProgressDisplay(stream, clock=lambda: 1.0)
    for done in range(101):
        display.update("models", done, 100, "atom")
    output = stream.getvalue()
    assert "0/100" in output
    assert "100/100 100.0%" in output
    assert len(output.splitlines()) <= 23


def test_thread_count_is_runtime_only_and_env_controlled(monkeypatch):
    assert "thread_count" not in YETIRANK_PARAMS
    monkeypatch.setenv("YETIRANK_THREADS", "3")
    assert thread_count() == 3
    monkeypatch.setenv("YETIRANK_THREADS", "auto")
    assert 1 <= thread_count() <= 8
    monkeypatch.setenv("CPCV_PARALLEL_LANES", "1")
    whole_machine = thread_count()
    monkeypatch.setenv("CPCV_PARALLEL_LANES", str(max(1, (os.cpu_count() or 1))))
    assert thread_count() == 1 <= whole_machine
    monkeypatch.setenv("YETIRANK_THREADS", "0")
    try:
        thread_count()
    except ValueError:
        pass
    else:
        raise AssertionError("non-positive thread count must be rejected")
