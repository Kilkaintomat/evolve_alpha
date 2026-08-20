from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    # Calculate liquidity-adjusted momentum: price deviation from VWAP scaled by volume
    # Using VWAP captures intraday liquidity pressure better than just open/high
    price_v_vwap = (c - vw) / c
    # Volume pressure: relative deviation of current volume from recent mean
    vol_ma = TS_MEAN(v, 20)
    vol_pressure = (v - vol_ma) / (vol_ma + 1e-9)
    # Combine price divergence and volume surge to identify potential reversals
    # Beta-neutralization is implicitly aided by cross-sectional ZSCORE
    raw_signal = price_v_vwap * vol_pressure
    # Apply cross-sectional ZSCORE to normalize and penalize outliers
    z_signal = ZSCORE(raw_signal)
    # Apply DECAYLINEAR to smooth the signal and reduce turnover churn
    # This addresses the high turnover regularizer noted in the lineage
    return DECAYLINEAR(z_signal, 10)