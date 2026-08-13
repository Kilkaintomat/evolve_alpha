from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SLOPE_T, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure friction: VWAP/Close divergence scaled by 5-day SMA to reduce noise
    vwap = panel['vwap'].unstack('secid')
    divergence = (close - vwap) / (vwap + 1e-12)
    divergence_smooth = divergence.rolling(5).mean()
    
    # 2. Liquidity shock mechanism: Correlate asset return with market-wide Amihud shock
    # Amihud is approximated as abs(return)/value; market-wide shock is the cross-sectional mean
    amihud = (ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
    mkt_amihud = amihud.mean(axis=1)
    liq_beta = CORR(ret, mkt_amihud, 60)
    
    # 3. Path quality: Filter by trend R^2 to avoid messy mean-reversion traps
    # This increases signal robustness and stabilizes Sharpe/Martin recency
    trend_quality = RSQUARE_T(close, 60)
    
    # 4. Signal construction: Slope of divergence * liquidity factor
    # Extended 120-day decay window to significantly reduce turnover
    divergence_slope = SLOPE_T(divergence_smooth, 20)
    alpha = divergence_slope * liq_beta * trend_quality
    
    # Return ranked signal to maintain cross-sectional neutrality for the long-only library
    return RANK(DECAYLINEAR(alpha, 120))