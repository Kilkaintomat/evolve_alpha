from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional computation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Parkinson range as a robust proxy for intraday volatility, using longer lookback (126) to reduce noise
    prange = (h / (lo + 1e-6)).rolling(126, min_periods=60).mean()
    
    # Microstructure: Intraday pressure (Close vs VWAP) normalized by robust volatility
    # Divergence reflects liquidity-driven price discovery inefficiencies
    micro = (c - vwap) / (c + 1e-6)
    pressure = micro / (prange + 1e-6)
    
    # Volume ratio to signal liquidity-driven intensity
    vol_ratio = v / v.rolling(60, min_periods=30).mean()
    
    # Combined signal logic with volatility suppression and pressure-based microstructure input
    # Using multiplicative interaction between liquidity and microstructure friction
    combined = pressure * vol_ratio
    
    # Increased smoothing window to 90 to significantly reduce turnover-related regularizer penalty
    # The decay mechanism ensures only persistent signals survive execution lag
    smoothed = DECAYLINEAR(combined, 90)
    
    # Residualize against market beta to isolate stock-specific alpha from systemic noise
    # Using 60-day window for adaptive beta estimation
    beta = REGBETA(ret, mkt, 60)
    factor = smoothed - (beta.shift(1) * mkt)
    
    # Cross-sectional RANK ensures stability and robustness for long-only book
    return RANK(factor)