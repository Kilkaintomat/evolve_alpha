from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates a volume-weighted, volatility-scaled microstructure signal.
    The signal identifies stocks with persistent intraday price pressure (Close/VWAP) 
    relative to their typical liquidity, scaled by realized volatility to prioritize 
    stable alpha opportunities.
    """
    # Access daily data; unstack to cross-sectional frame
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # Measure price pressure: relative deviation of Close from VWAP
    # Positive: buying pressure; Negative: selling pressure
    pressure = (c / v) - 1.0

    # Scale by relative turnover to ensure we prioritize liquid names
    # and filter for high-conviction price moves
    scaled_pressure = pressure * t

    # Normalize by trailing 20-bar standard deviation to dampen
    # signal during high-volatility regimes where RankIC becomes unstable
    vol_norm = scaled_pressure / (TS_STD(r, 20) + 1e-9)

    # Use 60-bar EMA to align with the estimated information decay horizon
    # (40 bars) while significantly reducing rank churn compared to 20-bar EMA
    smoothed_signal = EMA(vol_norm, 60)

    # Final cross-sectional ranking to produce the alpha factor
    return RANK(smoothed_signal)