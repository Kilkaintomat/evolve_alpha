"""Operator vocabulary exposed to factor candidates via `from helper import *`.

QuantaAlpha-style cross-sectional and time-series operators over a (begin, secid) frame.
Candidates compose these into one continuous factor. The harness owns time stepping and
look-ahead protection, so operators only describe the transform. Window arguments count
bars of the working horizon.
"""
from __future__ import annotations

import pandas as pd

__all__ = ["RANK", "ZSCORE", "TS_MEAN", "TS_STD", "TS_MAX", "DELTA", "DECAYLINEAR", "REGBETA"]


def RANK(x: pd.Series) -> pd.Series:
    """Cross-sectional rank in [0, 1] over the current bar."""
    raise NotImplementedError


def ZSCORE(x: pd.Series) -> pd.Series:
    """Cross-sectional z-score over the current bar."""
    raise NotImplementedError


def TS_MEAN(x: pd.Series, window: int) -> pd.Series:
    """Trailing rolling mean over *window* bars."""
    raise NotImplementedError


def TS_STD(x: pd.Series, window: int) -> pd.Series:
    """Trailing rolling standard deviation over *window* bars."""
    raise NotImplementedError


def TS_MAX(x: pd.Series, window: int) -> pd.Series:
    """Trailing rolling maximum over *window* bars."""
    raise NotImplementedError


def DELTA(x: pd.Series, periods: int) -> pd.Series:
    """Difference versus *periods* bars ago."""
    raise NotImplementedError


def DECAYLINEAR(x: pd.Series, window: int) -> pd.Series:
    """Linearly weighted moving average over *window* bars; recent bars weigh more."""
    raise NotImplementedError


def REGBETA(y: pd.Series, x: pd.Series, window: int) -> pd.Series:
    """Trailing rolling regression slope of *y* on *x* over *window* bars."""
    raise NotImplementedError
