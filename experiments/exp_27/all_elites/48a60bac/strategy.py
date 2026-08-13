from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Component: 5-day reversal (capture mean reversion)
    # Short-term reversals capture liquidity-driven price displacement not found in momentum
    rev = -1 * ret.rolling(5).sum()

    # 2. Volatility Component: Parkinson range volatility (20-day window)
    # Provides a regime-stable denominator to scale price moves by true volatility
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson.rolling(20).mean().pow(0.5) + 1e-6

    # 3. Residual Component: Short-term beta-residualized drift
    # Use 20-day residualized drift to maintain sensitivity to idiosyncratic trends
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    drift = resid.rolling(20).sum()

    # 4. Composite Signal Construction: Additive combination of reversal and scaled drift
    # This balances reversal mechanics with idiosyncratic trend info
    raw_signal = RANK(rev) + RANK(drift / vol_adj)

    # 5. Temporal Smoothing: Apply 20-day DECAYLINEAR to enforce persistence
    # Reducing from 60 to 20 improves responsiveness to recent market regime shifts
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional ranking enables stable beta-neutral projection
    return RANK(smoothed)