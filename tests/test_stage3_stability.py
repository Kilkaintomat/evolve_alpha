"""run_stage3 stability ranking: NaN-safe score coalescing.

cross_span_ic_stability fails closed with ic_year_sign_frac_full = NaN, and a
bare `float(x or 0.0)` lets that NaN through (float('nan') is truthy). A NaN in
the library sort key silently corrupts the ordering, so a factor that failed the
cross-span stability check could land at the TOP of the library instead of the
bottom. _finite() coalesces NaN/inf/None to a default; these tests lock that in.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_run_stage3():
    spec = importlib.util.spec_from_file_location(
        "run_stage3_stability_under_test", ROOT / "scripts" / "run_stage3.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_finite_coalesces_nan_none_inf():
    _finite = _load_run_stage3()._finite
    assert _finite(float("nan")) == 0.0
    assert _finite(None) == 0.0
    assert _finite("not a number") == 0.0
    assert _finite(float("inf")) == 0.0
    assert _finite(float("-inf")) == 0.0
    assert _finite(1.5) == 1.5
    # explicit sentinel default survives for the pnl_ulcer tie-break
    assert _finite(float("nan"), float("-inf")) == float("-inf")


def test_nan_stability_sinks_in_sort_not_floats_to_top():
    _finite = _load_run_stage3()._finite
    # a factor whose cross-span stability is NaN must rank BELOW finite ones.
    raw = {"good": 1.9, "bad_nan": float("nan"), "mid": 1.2}
    stab = {k: _finite(v) for k, v in raw.items()}
    order = sorted(stab, key=lambda f: stab[f], reverse=True)
    assert order == ["good", "mid", "bad_nan"]
    assert order[-1] == "bad_nan"   # the failed-stability factor sinks to the bottom
