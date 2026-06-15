"""Derive the {-1, 0, +1} alpha-signal from a continuous cross-sectional factor.

Top quantile maps to +1 (price rises), bottom to -1 (price falls), middle to 0 (price
holds), relative to the market. The factor is the evolution atom; the signal is a derived
artifact for the portfolio backtest and for reporting. Applied per bar.
"""
from __future__ import annotations

import pandas as pd

DEFAULT_QUANTILE = 0.2  # top and bottom 20 percent


def factor_to_signal(factor: pd.Series, *, quantile: float = DEFAULT_QUANTILE) -> pd.Series:
    """Map a cross-sectional factor (index = secid) to {-1, 0, +1} by rank quantile.

    NaN factor values abstain (signal 0). Ties resolve by average rank.
    """
    raise NotImplementedError("rank the cross-section on the bar, threshold at the top and bottom quantile")
