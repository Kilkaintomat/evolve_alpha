"""Tests for the two-head long/short ranking book."""
from __future__ import annotations

import numpy as np
import pandas as pd

from factor_portfolio.beta_neutral import simulate_beta_neutral
from factor_portfolio.dual_rank import (
    select_disjoint_sleeves,
    simulate_dual_rank_beta_neutral,
)


def _panel(n_bars: int = 400, n_names: int = 12) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(73)
    dates = pd.bdate_range("2020-01-01", periods=n_bars)
    names = [f"S{i:02d}" for i in range(n_names)]
    mkt = pd.Series(rng.normal(0.0, 0.007, n_bars), index=dates)
    betas = rng.uniform(0.5, 1.5, n_names)
    ret = pd.DataFrame(
        mkt.to_numpy()[:, None] * betas[None, :]
        + rng.normal(0.0, 0.006, (n_bars, n_names)),
        index=dates,
        columns=names,
    )
    panel = pd.DataFrame({"ret": ret.stack(future_stack=True)})
    panel["close"] = 100.0
    panel["mkt_ret"] = np.repeat(mkt.to_numpy(), n_names)
    panel["ruonia"] = 0.0
    panel.index.names = ["begin", "secid"]
    return panel.sort_index(), ret


def test_conflicting_heads_are_made_disjoint_and_backfilled():
    long = np.array([9.0, 8.0, 7.0, 6.0, 5.0, 4.0])
    short = np.array([9.0, 8.0, 7.0, 1.0, 6.0, 0.0])
    longs, shorts, overlap = select_disjoint_sleeves(
        long, short, np.ones(6, dtype=bool), top_k=2)
    assert overlap == 2
    assert len(longs) == len(shorts) == 2
    assert not (longs & shorts)


def test_mirrored_heads_reproduce_single_score_b2():
    panel, ret = _panel()
    factor = ret.rolling(20, min_periods=10).mean()
    single = simulate_beta_neutral(factor, panel, sim_start=ret.index[160],
                                   top_k=3, n_drop=1)
    dual = simulate_dual_rank_beta_neutral(factor, -factor, panel,
                                           sim_start=ret.index[160], top_k=3, n_drop=1)
    pd.testing.assert_series_equal(single.net, dual.net)
    pd.testing.assert_frame_equal(single.weights, dual.weights)
    assert dual.metrics["raw_overlap_frac"] == 0.0


def test_independent_heads_build_a_neutral_book():
    panel, ret = _panel()
    long_score = ret.rolling(20, min_periods=10).mean()
    short_score = ret.rolling(7, min_periods=4).std()
    res = simulate_dual_rank_beta_neutral(long_score, short_score, panel,
                                          sim_start=ret.index[160], top_k=3, n_drop=1)
    # Target weights are neutral when a rebalance is solved; positions then drift with
    # prices exactly as in the regular B2 book, so ex-post daily sums need not be zero.
    assert abs(res.realized_beta) < 0.2
    assert np.isfinite(res.metrics["net_pnl"])
    assert 0.0 <= res.metrics["raw_overlap_frac"] <= 1.0
