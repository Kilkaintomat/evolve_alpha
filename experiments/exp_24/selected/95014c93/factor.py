from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_STD, REGBETA, SMA_CN, DECAYLINEAR
from seed_pools.ops import SIGNEDPOWER

def _ite(cond, a, b):
    """Elementwise ternary conditional for frame alignment."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b), index=cond.index, columns=cond.columns)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and align to (begin x secid)
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # Stabilize the liquidity/volatility regime indicator using moving averages to reduce noise
    smoothed_vol = SMA_CN(vol, 20, 1)
    
    # Construct the signal: hybridize return sign with liquidity regime
    # Using turnover instead of price-volatility reduces sensitivity to intraday noise
    base = _ite(r < 0, smoothed_vol, c)
    
    # Apply non-linear transformation for skewness capture
    signal = SIGNEDPOWER(base, 2.0)
    
    # Introduce decay for time-series persistence
    signal = DECAYLINEAR(signal, 10)
    
    # Residualize against the market to ensure beta-neutrality
    # This forces the factor to capture idiosyncratic rather than market-driven variance
    beta = REGBETA(signal, mkt, 250).shift(1)
    residual_signal = signal - beta * mkt
    
    # Final ranking across the cross-section
    return RANK(residual_signal)