"""Task 4: per-block consistency metrics from the walk-forward.

WalkForwardResult.blocks holds one {start, end, net_pnl, mdd} entry per
minitest window, computed from that segment's OWN daily rows (not the
stitched curve) — see run_walkforward's in-loop `piece`/`seg`. metrics
carries the two aggregates: block_pos_frac (share of blocks with net_pnl>0)
and worst_block_mdd (max per-block mdd), so selection can require "good
across every block", not just good on average.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import foundation.tz_walkforward as w


def _mk_panel(n_bars=90, n_names=4, price=100.0, ruonia=0.0, seed=1):
    """(begin, secid) panel with the columns build_tz_data reads; adapted from
    tests/test_tz_sim.py:_mk_panel."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2019-01-07", periods=n_bars, freq="B")
    cols = [f"S{i}" for i in range(n_names)]
    px = pd.DataFrame(price * np.exp(np.cumsum(rng.normal(0, 0.005, (n_bars, n_names)), axis=0)),
                      index=dates, columns=cols)
    long_px = px.stack()
    long_px.index.names = ["begin", "secid"]
    pan = pd.DataFrame({"close": long_px, "adj_close": long_px, "dividend": 0.0,
                        "shares_factor": 1.0, "ruonia": ruonia,
                        "ret": long_px.groupby(level="secid").pct_change()})
    return pan, px


def _flat_factor(px, top):
    """Constant scores: top `top` names always selected (tests/test_tz_sim.py)."""
    f = pd.DataFrame(np.nan, index=px.index, columns=px.columns)
    for i, c in enumerate(px.columns):
        f[c] = float(len(px.columns) - i) if i < top else 0.0
    return f


def test_blocks_and_consistency_metrics():
    """Tiny windows go in as call-time kwargs (mini_train/val/minitest/step are all
    local parameters of run_walkforward, not module globals), so a short synthetic
    panel clears >=2 minitest blocks fast without any ALPHA_WF_*/reload detour —
    see test_module_globals_unchanged_after_block_test below for why that matters."""
    pan, px = _mk_panel()
    factor_wide = _flat_factor(px, 2)

    result = w.run_walkforward(pan, factor_wide, sim_start=px.index[0],
                               mini_train=10, val=10, minitest=10, step=10)

    assert len(result.blocks) >= 2

    for b in result.blocks:
        assert set(b.keys()) == {"start", "end", "net_pnl", "mdd"}
        assert isinstance(b["start"], pd.Timestamp)
        assert isinstance(b["end"], pd.Timestamp)
        assert b["start"] <= b["end"]
        assert b["mdd"] >= 0.0

    # blocks are sequential, non-overlapping minitest windows
    for prev, nxt in zip(result.blocks, result.blocks[1:]):
        assert prev["end"] < nxt["start"]

    assert 0.0 <= result.metrics["block_pos_frac"] <= 1.0
    assert result.metrics["worst_block_mdd"] >= 0.0

    # the two aggregates match their definitions over result.blocks exactly
    expected_frac = sum(b["net_pnl"] > 0 for b in result.blocks) / len(result.blocks)
    assert result.metrics["block_pos_frac"] == pytest.approx(expected_frac)
    assert result.metrics["worst_block_mdd"] == pytest.approx(
        max(b["mdd"] for b in result.blocks))


def test_module_globals_unchanged_after_block_test():
    """Review fix (Task 4): the previous test used to control window sizes via
    monkeypatch.setenv(ALPHA_WF_*) + importlib.reload(foundation.tz_walkforward),
    which left the module's process-global MINI_TRAIN/MINITEST/STEP mutated for the
    rest of the pytest process — monkeypatch only restores env vars, not a reload's
    effect. run_walkforward's mini_train/val/minitest/step kwargs make that detour
    unnecessary; this test proves the module globals still hold their production
    defaults (100 = 70 mini-train + 30 val lookback, minitest 30, step 30) after the
    block-consistency test above has run."""
    assert w.MINITEST == 30
    assert w.STEP == 30
