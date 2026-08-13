from __future__ import annotations
import pandas as pd
from helper import REGBETA, SLOPE_T, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide formats for cross-sectional calculation
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['value'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    
    # Isolate idiosyncratic alpha: subtract beta-exposure from raw returns
    # Using a 250-bar rolling window to ensure beta reflects the current regime
    beta = REGBETA(r, mkt, 250)
    res_ret = r - (beta * mkt)
    
    # Liquidity-flow: calculate trend of residualized returns relative to market
    # Penalty for high turnover/noise using SLOPE_T and volume
    trend = SLOPE_T(res_ret.cumsum(), 60)
    
    # Amihud-like noise reduction: penalize volatility that occurs on low ruble turnover
    # This filters out lottery-like price spikes and focuses on high-conviction momentum
    noise_filter = 1.0 / (1.0 + (abs(r) / (v + 1e-9)))
    liq_adj_signal = trend * noise_filter
    
    # Apply EMA smoothing (60-day) to reduce annual turnover and stabilize holdings
    # This provides a longer horizon signal consistent with institutional persistence
    smooth = EMA(liq_adj_signal, 60)
    
    # Cross-sectional Z-score and Rank for signal normalization
    # This ensures the final output is robust to market-wide volatility levels
    final_signal = ZSCORE(smooth)
    return RANK(final_signal)