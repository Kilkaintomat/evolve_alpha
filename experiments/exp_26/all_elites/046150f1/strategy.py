from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Volatility Regime-Gate: Parkinson range to differentiate intraday momentum vs overnight gaps
    # Dampens signal exposure during high-volatility tail-risk regimes
    parkinson_vol = ((np.log(high) - np.log(low))**2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + EMA(parkinson_vol, 60))

    # 2. Overnight Gap with Log Volume Conviction (Rank normalized for stability)
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
    # Increased smoothing to 60 to reduce churn as per insight
    gap_signal = RANK(EMA(gap_conviction, 60))

    # 3. Intraday Price Pressure (Mean Reversion Component)
    # Re-weighted higher (0.5) to improve IC consistency
    pressure = RANK((close / (vwap + 1e-9)) - 1.0)

    # 4. Composite Alpha Generation: Combine signals with vol-gated weights
    # Emphasize mean reversion pressure to capture intraday noise
    raw_signal = (0.2 * gap_signal) - (0.5 * pressure)
    alpha_gated = raw_signal * vol_gate

    # 5. Market Neutralization: Residualize to alpha and stabilize
    beta = REGBETA(ret, mkt, 60)
    resid_alpha = alpha_gated - (beta.shift(1) * mkt)

    # 6. Final cross-sectional ZSCORE for stable book construction
    # ZSCORE mitigates cross-sectional dispersion in ranking
    return ZSCORE(resid_alpha)