from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for efficient cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure reversal components
    # Overnight gap captures institutional rebalancing; intraday pressure captures VWAP deviation
    prev_c = SHIFT(c, 1)
    overnight_ret = (o - prev_c) / (prev_c + 1e-9)
    intraday_pressure = (c - v) / (v + 1e-9)
    
    # Raw reversal signal: aggregate and flip sign to capture mean reversion
    raw_alpha = -(overnight_ret + intraday_pressure)
    
    # 2. Liquidity conditioning
    # Use 60-bar rolling median to robustly estimate liquidity and penalize noisy/illiquid names
    # This stabilizes the factor across the universe and prevents outliers
    med_val = val.rolling(60).median()
    liquidity_scaler = 1.0 / (med_val + 1e6)
    conditioned_alpha = raw_alpha * liquidity_scaler
    
    # 3. Market neutralization
    # Isolate idiosyncratic alpha by removing beta exposure
    beta = REGBETA(ret, mkt, 250)
    res_alpha = conditioned_alpha - (beta.shift(1) * mkt)
    
    # 4. Smoothing
    # 60-bar DECAYLINEAR enforces persistence and manages turnover costs effectively
    smoothed_alpha = DECAYLINEAR(res_alpha, 60)
    
    # 5. Final cross-sectional normalization
    # ZSCORE ensures robust ranking for long-only book construction
    return ZSCORE(smoothed_alpha)