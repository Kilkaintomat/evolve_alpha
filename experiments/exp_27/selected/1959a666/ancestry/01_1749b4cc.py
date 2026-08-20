from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """ 
    Mechanism: Overnight Gap vs Intraday Range liquidity divergence.
    Overnight gaps represent information processing, while the range represents 
    intraday liquidity dynamics. The ratio captures institutional rebalancing 
    patterns persistent across days, reducing turnover vs short-term reversal.
    """
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # Calculate overnight gap as (Open - Previous Close) / Previous Close
    # This captures the information-heavy overnight move.
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)

    # Calculate intraday range as (High - Low) / Close
    # This captures the volatility/liquidity aspect of the day.
    range_ = (h - l) / c

    # Divergence: gap relative to range, smoothed to reduce noise and turnover.
    # We use EMA(21) to ensure the signal persists beyond one day, meeting 
    # the turnover target of <10x per year.
    raw_signal = EMA(gap / (range_ + 1e-6), 21)

    # Use -1 * RANK to exploit the tendency for gaps to reverse when 
    # they exceed the daily liquidity capacity (volatility range).
    # This represents a microstructure-based reversal mechanism.
    return -1 * RANK(raw_signal)