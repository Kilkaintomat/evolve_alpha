from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # VWAP estimation: value / volume
    vwap = val / vol.replace(0, float('nan'))
    
    # Divergence signal: (VWAP - Close) / Close captures microstructure liquidity pressure
    divergence = (vwap - c) / c
    
    # Amihud liquidity measure: abs_ret / value
    amihud = (ret.abs()) / (val + 1e-6)
    
    # Parkinson volatility as noise scaler
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    
    # Combine divergence with liquidity and volatility conditions
    # We use a negative sign to target short-term reversal (mean reversion)
    raw_signal = -1.0 * divergence / (amihud * parkinson_vol.rolling(20).mean() + 1e-9)
    
    # Residualize against market returns to isolate idiosyncratic component
    beta = REGBETA(raw_signal, mkt, 250)
    residual_signal = raw_signal - (SHIFT(beta, 1) * mkt)
    
    # Apply 10-bar decay to improve responsiveness to fresh alpha signal
    smoothed_signal = DECAYLINEAR(residual_signal, 10)
    
    # Cross-sectional ZSCORE to normalize cross-section for the long-only book
    return ZSCORE(smoothed_signal)