from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume metrics
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-neutralization: compute trailing 250-bar beta to isolate idiosyncratic returns
    # This addresses the lack of beta-neutral skill in previous iterations
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Calculate components of reversal: overnight gap and intraday pressure
    # These capture microstructure inefficiencies that revert over time
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_pressure = (c / v) - 1
    
    # Base reversal signal combined with robust liquidity weighting
    # Log-transforming value makes the filter less sensitive to volume outliers
    raw_alpha = - (overnight_ret + intraday_pressure + resi_ret)
    liquidity_filter = (ret.abs() / (LOG(val + 1) + 1))
    
    # Parkinson Volatility conditioning
    # Use a clamped log-transformed range to penalize instability
    parkinson_vol = LOG(h / (l + 1e-9) + 1)**2
    conditioned_alpha = (raw_alpha * liquidity_filter) / (parkinson_vol + 1e-3)
    
    # Rank-transform before smoothing to ensure robust cross-sectional distribution
    ranked_alpha = ZSCORE(conditioned_alpha)
    
    # Increased decay window (120 bars) to force signal persistence
    # This directly addresses high turnover and improves signal-to-noise ratio
    smoothed_alpha = DECAYLINEAR(ranked_alpha, 120)
    
    # Final cross-sectional normalization
    return ZSCORE(smoothed_alpha)