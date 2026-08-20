from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_SUM, RANK, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Exogenous context for macro-regime

    # 1. VWAP-Close Divergence (Microstructure proxy):
    # Captures intraday buying/selling pressure relative to the average price.
    divergence = (close - vwap) / (high - low + 1e-9)

    # 2. Liquidity Stability Filter:
    # Penalizes stocks with transient volume spikes.
    median_turnover = TS_MEAN(turnover, 60)
    stability_weight = turnover / (median_turnover + 1e-9)

    # Combine divergence with stability
    raw_signal = divergence * stability_weight

    # 3. Macro-Regime Conditioning:
    # Detect 20-day trend in USDRUB to flip signal sign.
    usdrub_trend = usdrub - usdrub.shift(20)
    regime_sign = np.sign(usdrub_trend).replace(0, 1)  # Ensure non-zero sign

    # Apply regime conditioning and cross-sectional normalization
    factor = raw_signal * regime_sign
    
    # Return cross-sectional rank to focus on relative performance
    return RANK(factor)