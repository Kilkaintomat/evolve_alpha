from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR to increase signal persistence
    # Using volume conviction to scale the trend component
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_ratio, 120)

    # 2. Volatility Dampener: Use ATR (range) instead of squared Parkinson
    # ATR captures daily range volatility more robustly for rank consistency
    atr = (high - low) / (close + 1e-9)
    vol_dampener = 1.0 / (1.0 + RANK(atr.rolling(60).mean()))

    # 3. Microstructure Filter: Close-to-VWAP reversion complemented by Amihud-style impact
    # Amihud proxy (abs_return / value) to capture liquidity-based price pressure
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    amihud_proxy = (ret.abs() / (panel['value'].unstack('secid') + 1e-9)).rolling(60).mean()
    
    # 4. Signal Synthesis: Combine using normalized weights for independence
    # The liquidity signal provides a structural counter-weight to momentum
    raw_signal = (RANK(trend) - (0.3 * RANK(micro_reversion)) + (0.2 * RANK(amihud_proxy))) * vol_dampener

    # Return final ranked output for beta-neutral execution
    return RANK(raw_signal)