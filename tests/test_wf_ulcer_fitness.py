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
