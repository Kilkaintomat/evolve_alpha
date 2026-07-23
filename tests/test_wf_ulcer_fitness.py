# tests/test_wf_ulcer_fitness.py
import numpy as np, os
from foundation.tz_walkforward import tz_metrics  # tz_metrics(path/returns...) — adapt to real signature

def test_ulcer_and_fitness(monkeypatch):
    monkeypatch.setenv("ALPHA_ULCER_LAMBDA","10.0")
    import importlib, foundation.tz_walkforward as w; importlib.reload(w)
    path = np.array([1.0, 1.1, 1.0, 1.2])           # +20% total, one 9.1% dip
    m = w.tz_metrics_from_path(path)                 # helper added in Step 3
    peak = np.maximum.accumulate(path); dd = path/peak - 1
    exp_ulcer = float(np.sqrt(np.mean(dd**2)))
    assert abs(m["ulcer"] - exp_ulcer) < 1e-12
    assert abs(m["pnl_ulcer_fitness"] - ((path[-1]-1) - 10.0*exp_ulcer)) < 1e-12


def test_tz_metrics_end_to_end():
    """tz_metrics() itself (not just the pure tz_metrics_from_path helper) must
    expose ulcer / net_pnl / pnl_ulcer_fitness, self-consistent under whatever
    ULCER_LAMBDA is currently live on the module (read at call time, not
    hardcoded, since an earlier test in this file reloads the module under a
    different env value and that mutation persists for the rest of the
    process)."""
    import pandas as pd
    import foundation.tz_walkforward as tzw

    # minimal valid `daily`: the columns tz_metrics actually reads off the
    # frame (equity, ret, cash_frac, n_held, fee), same shape TZPortfolioSim.run
    # produces (date index, ret = equity.pct_change()). A short rising path
    # with one dip and a partial-then-full recovery over a handful of bars.
    idx = pd.date_range("2024-01-02", periods=6, freq="B")
    equity = pd.Series([1.00, 1.05, 1.10, 1.04, 1.08, 1.12], index=idx)
    daily = pd.DataFrame({"equity": equity, "fee": 0.0, "n_held": 5, "cash_frac": 0.1})
    daily["ret"] = daily["equity"].pct_change()

    m = tzw.tz_metrics(daily)

    for key in ("ulcer", "net_pnl", "pnl_ulcer_fitness"):
        assert key in m
    assert abs(m["net_pnl"] - (equity.iloc[-1] / equity.iloc[0] - 1.0)) < 1e-12
    assert abs(m["pnl_ulcer_fitness"] - (m["net_pnl"] - tzw.ULCER_LAMBDA * m["ulcer"])) < 1e-12
