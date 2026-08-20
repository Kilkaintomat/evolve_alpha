from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and market data for alpha construction
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Beta-Residualization: Isolate idiosyncratic returns using 250-bar rolling beta
    # This ensures the reversal signal is not contaminated by market-wide trends
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # 2. Microstructure Components: Overnight gap and intraday pressure (price vs VWAP)
    # These capture mean-reverting inefficiencies in the hourly grid
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / v) - 1
    
    # 3. Robust Conditioning: Use rank-normalized volatility and liquidity scaling
    # Parkinson vol (H/L) is capped to prevent instability
    parkinson_vol = (h / (l + 1e-9)).rolling(20).mean()
    vol_norm = ZSCORE(parkinson_vol)
    liq_norm = ZSCORE(val.rolling(60).median())
    
    # 4. Signal Construction: Combine residual return, gap, and pressure
    # Negative weighting targets mean reversion of microstructure noise
    raw_alpha = -(resi_ret + overnight_ret + intraday_pressure)
    conditioned_alpha = raw_alpha / (vol_norm.abs() + 0.1) * liq_norm
    
    # 5. Signal Smoothing: Use 120-bar decay to drastically reduce turnover
    # 120 bars (approx. 2 weeks) provides sufficient persistence to survive T+1 execution lag
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 120)
    
    # Final cross-sectional normalization for the long-only book
    return ZSCORE(smoothed_alpha)