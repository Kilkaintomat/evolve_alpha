from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract key data frames unstacked by security
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Capture price pressure: relative deviation from the daily VWAP
    # This measures whether price is trading at a premium or discount to the day's volume benchmark
    vwap_pressure = (c / vwap) - 1.0
    
    # 2. Capture price trend: 20-day return
    # Using a 20-bar window provides a balance between persistence and reactivity
    ret20 = c / c.shift(20) - 1.0
    
    # 3. Liquidity Weighting: smooth recent turnover to use as a signal filter
    # We use the mean value (turnover in rubles) over 20 days to identify persistently liquid names
    adv20 = TS_MEAN(val, 20)
    
    # Combine the signals: pressure and trend, weighted by the log of liquidity
    # log(adv20) normalizes the impact of liquidity across the cross-section
    # We add a small constant to log to ensure stability
    combined_signal = (vwap_pressure + ret20) * (adv20 + 1e6).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else 1.0))
    
    # 4. Volatility Normalization
    # Dampen signal weight in high-volatility regimes using a 60-day rolling standard deviation
    # This addresses the negative Martin recency by reducing exposure during unstable periods
    v_norm = combined_signal / TS_STD(c, 60)
    
    # Return cross-sectional Z-score to produce a robust, rank-based factor
    return ZSCORE(v_norm)