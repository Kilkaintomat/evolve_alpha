from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA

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
    
    # 2. Smooth signal using DECAYLINEAR(60) to reduce high signal turnover
    # Longer window targets higher rank autocorrelation (~0.8) and reduces churn
    smoothed_signal = DECAYLINEAR(vwap_pressure, 60)
    
    # 3. Beta-neutralize the factor signal to isolate idiosyncratic alpha
    # 252-day trailing beta captures stable risk profile
    beta = REGBETA(ret, mkt_ret, 252)
    neutralized = smoothed_signal - (beta * mkt_ret.shift(1))
    
    # 4. Integrate a liquidity dampener: weight factor by turnover ratio
    # Reduces exposure to illiquid names to lower execution slippage costs
    # Use EMA to dampen the turnover signal itself for robustness
    dampener = turnover.ewm(span=20, adjust=False).mean()
    final_factor = neutralized * dampener
    
    return final_factor