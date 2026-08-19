from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # VWAP-based liquidity pressure proxy: relative cost
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / adj_c
    
    # Parkinson volatility proxy (20-bar) for faster noise scaling
    parkinson_vol = (hi / lo).rolling(20).mean()
    
    # Beta-neutralized returns to isolate idiosyncratic component
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # 5-bar return jump component to capture microstructure reversal/momentum
    ret_5 = adj_c / SHIFT(adj_c, 5) - 1
    
    # Combine idiosyncratic reversal (60-bar min) with short-term jump dynamics
    # Scaling by liquidity pressure and volatility to normalize signal impact
    reversal_raw = beta_neutral_ret.rolling(60).min()
    raw_signal = (reversal_raw + 0.5 * ret_5) / (liquidity_pressure * parkinson_vol + 1e-6)
    
    # Smoothed signal using 15-bar DECAYLINEAR to improve agility and reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 15)
    
    # Cross-sectional ZSCORE to stabilize relative ranking for the long-only book
    return ZSCORE(smoothed_signal)