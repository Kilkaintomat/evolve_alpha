"""tk_pnl_ulcer ported into the live validator + no silent fitness fallback.

Ported from alpha_factors_tk_ulcer on 2026-07-23 so the live contour can optimize
net_pnl - lambda*Ulcer directly, and the old out.get(METRIC, calmar) fallback is
replaced by a loud import-time error (a wrong/missing metric name used to silently
optimize calmar). Subprocess imports keep the module's import-time env reads from
polluting the pytest session.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _import_validate(metric):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    if metric is None:
        env.pop("ALPHA_FITNESS_METRIC", None)
    else:
        env["ALPHA_FITNESS_METRIC"] = metric
    code = ("import alpha_factors.validate as v;"
            "print(v.FITNESS_METRIC, v.TK_MODE, v.TK_ULCER_LAMBDA)")
    return subprocess.run([sys.executable, "-c", code], env=env,
                          capture_output=True, text=True)


def test_unknown_metric_raises_at_import():
    r = _import_validate("bogus_metric")
    assert r.returncode != 0
    assert "not a recognized fitness metric" in r.stderr


def test_tk_pnl_ulcer_wires_with_lambda_12_4():
    r = _import_validate("tk_pnl_ulcer")
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["tk_pnl_ulcer", "True", "12.4"]


def test_tk_martin_wires():
    r = _import_validate("tk_martin")
    assert r.returncode == 0, r.stderr
    assert r.stdout.split()[:2] == ["tk_martin", "True"]


def test_default_is_calmar_non_tk():
    r = _import_validate(None)
    assert r.returncode == 0, r.stderr
    metric, tk_mode = r.stdout.split()[:2]
    assert metric == "calmar" and tk_mode == "False"


def test_empty_env_falls_back_to_calmar():
    r = _import_validate("")
    assert r.returncode == 0, r.stderr
    assert r.stdout.split()[0] == "calmar"
