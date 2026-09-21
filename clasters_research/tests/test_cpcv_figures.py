"""Contract tests for the CPCV figures module and the identity control driver.

Covers the per-period metric cut, the RankIC-only rule for equity lines, the paired
baseline counts and the identity cell shape. Nothing here draws a figure against real
artifacts: the drawing code is exercised on a synthetic two-config run in a temp dir.
"""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
import pytest

from clasters import cpcv_figures as figs
from clasters import cpcv_identity as identity
from clasters import grid


def _daily(net: np.ndarray, start="2014-01-06") -> pd.DataFrame:
    index = pd.bdate_range(start, periods=len(net), name="begin")
    equity = (1 + net).cumprod()
    peak = np.maximum.accumulate(np.maximum(equity, 1.0))
    return pd.DataFrame({"rankic": np.linspace(0.01, 0.05, len(net)), "n_names": 50,
                         "net": net, "equity": equity, "drawdown": 1 - equity / peak}, index=index)


def test_period_rows_cut_at_group_boundaries_and_rebase_equity():
    net = np.array([0.01, -0.02, 0.03, 0.0, 0.02, -0.05, 0.01, 0.04])
    daily = _daily(net)
    groups = pd.DataFrame({"begin": daily.index, "group": [0, 0, 0, 0, 1, 1, 1, 1]})
    rows = figs.period_rows(daily, groups, bars_per_year=252.0)
    assert [r["group"] for r in rows] == [0, 1]
    assert rows[0]["n_days"] == 4 and rows[1]["n_days"] == 4
    # second period is rebased: its own compounding, its own drawdown from a peak >= 1
    second = net[4:]
    equity = np.cumprod(1 + second)
    peak = np.maximum.accumulate(np.maximum(equity, 1.0))
    assert rows[1]["pnl"] == pytest.approx(equity[-1] - 1)
    assert rows[1]["max_drawdown"] == pytest.approx(float((1 - equity / peak).max()))
    assert rows[1]["sharpe"] == pytest.approx(second.mean() / second.std(ddof=1) * math.sqrt(252.0))
    assert rows[0]["start"] == "2014-01-06" and rows[1]["end"] == daily.index[-1].date().isoformat()


def test_period_rows_refuse_dates_outside_calendar():
    daily = _daily(np.zeros(4))
    groups = pd.DataFrame({"begin": daily.index[:3], "group": [0, 0, 0]})
    with pytest.raises(ValueError, match="outside"):
        figs.period_rows(daily, groups, bars_per_year=252.0)


def _metrics() -> pd.DataFrame:
    rows = []
    for cid, ic, sharpe, dd in [("average__medoid__K5", 0.03, 0.2, 0.5),
                                ("kmeans__best_fit__K50", 0.05, 0.7, 0.4),
                                ("gmm__cluster_mean__K100", 0.04, 0.9, 0.3)]:
        for path in range(1, 8):
            rows.append(dict(config_id=cid, combiner="equal_rank", path=path, mean_rankic=ic + 0.001 * path,
                             sharpe=sharpe, max_drawdown=dd, pnl=1.0, calmar=0.5, **grid.parse_config_id(cid)))
    return pd.DataFrame(rows)


def test_equity_lines_follow_rankic_not_pnl_or_sharpe():
    chosen = figs.top_by_rankic(_metrics(), "equal_rank", n=2)
    assert chosen == ["kmeans__best_fit__K50", "gmm__cluster_mean__K100"]


def test_config_summary_counts_paths_against_baseline_pairwise():
    metrics = _metrics()
    baseline = pd.DataFrame([dict(config_id="identity__strong__K263", combiner="equal_rank", path=p,
                                  mean_rankic=0.04, sharpe=0.5, max_drawdown=0.45, pnl=1.0, calmar=0.5,
                                  algorithm="identity", representative="strong", k=263) for p in range(1, 8)])
    summary = figs.config_summary(metrics, baseline).set_index("config_id")
    assert summary.loc["gmm__cluster_mean__K100", "paths_sharpe_above_baseline"] == 7
    assert summary.loc["gmm__cluster_mean__K100", "paths_maxdd_below_baseline"] == 7
    assert summary.loc["average__medoid__K5", "paths_sharpe_above_baseline"] == 0
    assert summary.loc["kmeans__best_fit__K50", "n_paths_vs_baseline"] == 7
    assert summary.loc["kmeans__best_fit__K50", "sharpe_median"] == pytest.approx(0.7)


def test_identity_cell_is_the_single_out_of_grid_control(cfg):
    cell = identity.identity_cell(cfg)
    assert cell["config_id"] == "identity__strong__K263"
    assert cell["k"] == cfg["controls"]["strong_k263_identity"]["n"] == 263
    assert cell["algorithm"] == "average"  # deterministic cut at K = n through the frozen interface
    assert grid.parse_config_id(cell["config_id"])["k"] == 263
    assert cell["config_id"] not in {c["config_id"] for c in grid.main_cells(cfg)}


def test_identity_cell_rejects_k_not_equal_n(cfg):
    broken = json.loads(json.dumps(cfg))
    broken["controls"]["strong_k263_identity"]["k"] = 262
    with pytest.raises(ValueError, match="K == n"):
        identity.identity_cell(broken)
