from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    adv = val.rolling(60).median()

    # 1. Microstructure: Volume-conditioned VWAP divergence
    # Targets institutional friction by scaling price divergence by relative liquidity
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
    
    # 2. Overnight Gap behavior: Capture information asymmetry between sessions
    gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Path-Quality: Parkinson range volatility term structure
    # Used as a cross-sectional filter to normalize signal by vol regime
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = EMA(parkinson, 20)
    vol_long = EMA(parkinson, 120)
    vol_struct_filter = vol_short / (vol_long + 1e-6)
    
    # 4. Residual Momentum: Use DECAYLINEAR to emphasize recent trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 5. Composite signal: Combine momentum, gap, and volume-friction
    # We utilize RANK here to force the volatility term structure to act as a cross-sectional norm
    raw_signal = momentum - 0.1 * vwap_divergence + 0.2 * gap
    
    # 6. Final ranking: Apply rank-based vol filtering for stability
    # Combining rank-normalization of the signal with the vol-structure ensures robust alpha delivery
    return RANK(DECAYLINEAR(raw_signal, 20)) - RANK(vol_struct_filter)