from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Parkinson-based range skewness
    # Captures intraday range asymmetry as a proxy for microstructure exhaustion
    range_val = np.log(np.maximum(high / (low + 1e-6), 1.0001))
    range_skew = range_val.rolling(40).skew()
    
    # 2. Path-Quality: Parkinson range volatility scaled for stability
    # Using 40-bar window to align with observed information decay
    vol_proxy = DECAYLINEAR(range_val**2, 40)
    
    # 3. Residual Momentum: Idiosyncratic component with synchronized 40-bar decay
    # Beta estimation window 40 to be responsive to current regime shifts
    beta = REGBETA(ret, mkt, 40)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 4. Integrate signals with rank-based liquidity filter
    # Amihud-shock intensity identifies sudden changes in tradability
    amihud = (ret.abs() / (val + 1e-10)).rolling(40).median()
    liquidity_filter = RANK(-amihud)
    
    # 5. Composite signal construction
    # Momentum adjusted by range skew to identify idiosyncratic stress
    raw_signal = (momentum + (0.5 * range_skew)) * liquidity_filter
    
    # 6. Final normalization by volatility proxy and cross-sectional rank
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    return ZSCORE(scaled_signal)