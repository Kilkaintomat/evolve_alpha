from __future__ import annotations
import pandas as pd
from helper import EMA, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Identify microstructure friction via price-VWAP divergence
    # Dividing by (vwap + 1e-12) ensures numerical stability
    vwap_pressure = (close - vwap) / (vwap + 1e-12)
    
    # 2. Smooth signal using EMA(250) to drastically reduce turnover
    # Longer EMA targets persistent alpha and stabilizes cross-sectional ranking
    smoothed_signal = EMA(vwap_pressure, 250)
    
    # 3. Adaptive Beta-neutralization to isolate idiosyncratic alpha
    # 60-day window is more responsive to recent regime shifts than annual windows
    beta = REGBETA(ret, mkt_ret, 60)
    neutralized = smoothed_signal - (beta * mkt_ret.shift(1))
    
    # 4. Integrate a liquidity dampener: weight factor by turnover
    # Using rank-normalization post-weighting maintains cross-sectional uniformity
    dampener = turnover.ewm(span=20, adjust=False).mean()
    weighted_signal = neutralized * dampener
    
    # Return the final ranked signal to ensure robust long-only book execution
    return RANK(weighted_signal)