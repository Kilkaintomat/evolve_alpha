"""calmar_from_path: quasi-cash paths are capped, genuine drawdowns are not floored.

The old 1e-9 guard let a near-monotone (quasi-cash) equity path report an
essentially unbounded Calmar, which then dominated any library ranking that
ordered by calmar -- the exp35/36 micro-drawdown degeneration. scoring.py now
floors the drawdown magnitude at _MDD_FLOOR and clips the ratio to _CALMAR_CAP
so such a book cannot outrank a genuine factor by orders of magnitude, while a
book with a real drawdown keeps its true (uncapped, unfloored) Calmar.
"""
from __future__ import annotations

import numpy as np

from foundation.scoring import _CALMAR_CAP, _MDD_FLOOR, calmar_from_path


def test_quasi_cash_path_is_capped():
    # near-monotone rise 1.0 -> 2.0 over 252 bars with a single 0.2% dip.
    # cagr = 2.0**(252/252) - 1 = 1.0; raw drawdown magnitude 0.002 would give
    # calmar 500, but the floor (0.01) plus the cap (50) hold it at _CALMAR_CAP.
    n = 252
    path = np.linspace(1.0, 2.0, n)
    path[100] = path[99] * (1.0 - 0.002)   # tiny dip, magnitude < _MDD_FLOOR
    out = calmar_from_path(path, annual_days=n)
    assert out == _CALMAR_CAP


def test_genuine_drawdown_is_not_floored():
    # a real 20% drawdown: up to 1.25 (peak), down to 1.0 ((1.0-1.25)/1.25 = -0.20),
    # recover to 1.20 final. annual_days=size => cagr = 1.20 - 1 = 0.20; the drawdown
    # magnitude 0.20 is well above _MDD_FLOOR, so calmar = 0.20 / 0.20 = 1.0 exactly,
    # neither floored nor capped.
    up = np.linspace(1.00, 1.25, 30)
    down = np.linspace(1.25, 1.00, 30)[1:]
    recover = np.linspace(1.00, 1.20, 30)[1:]
    path = np.concatenate([up, down, recover])
    out = calmar_from_path(path, annual_days=path.size)
    assert abs(out - 1.0) < 1e-9
    assert out < _CALMAR_CAP


def test_sentinels_unchanged():
    # existing sentinels must survive the cap/floor edit.
    assert calmar_from_path([1.0, 1.1, 1.2]) == 0.0          # too few points (<5)
    assert calmar_from_path([1.0, 0.9, 0.5, 0.2, 0.0]) == -10.0  # final <= 0
