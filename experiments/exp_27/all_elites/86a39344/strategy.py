from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Component: Liquidity-conditioned drift
    # Use volume-relative turnover to dampen noise-driven reversals
    med_vol = vol.rolling(60).median()
    vol_ratio = vol / (med_vol + 1e-9)
    
    # Calculate beta-residual drift to capture idiosyncratic trends
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    # Rank-based conditioning ensures robust integration
    liquidity_drift = RANK(resid.rolling(20).sum()) * RANK(vol_ratio)

    # 2. Volatility Component: Parkinson range volatility relative to 60-day mean
    # Provides a regime-stable denominator to scale price moves
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
    vol_adj = vol_norm.pow(0.5)

    # 3. Composite Signal Construction: Additive balance of drift and volatility-scaling
    # This balances reversal mechanics with idiosyncratic trend info
    raw_signal = RANK(liquidity_drift) / (vol_adj + 1e-6)

    # 4. Temporal Smoothing: Apply 30-day DECAYLINEAR to enforce persistence
    # Increased window to 30 to reduce turnover while maintaining regime sensitivity
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional ranking enables stable beta-neutral projection
    return RANK(smoothed)