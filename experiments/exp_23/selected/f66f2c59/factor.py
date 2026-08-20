from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Responsive blend of 20 and 40-day decay to capture trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 2. Microstructure: Corwin-Schultz spread proxy to penalize illiquid names
    spread = np.log(high / (low + 1e-9)).rolling(20).mean()

    # 3. Liquidity Alpha: Amihud shock with continuous smoothing to gate signal intensity
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_scale = 1.0 / (1.0 + np.exp(5 * (amihud_rel - 1.0)))

    # 4. Volatility Regime: Parkinson range ratio smoothed to act as a regime gate
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-9)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))

    # 5. Composite signal: Blend momentum and liquidity, gated by volatility regimes
    raw_signal = (RANK(momentum) * liquidity_scale) - (0.3 * RANK(spread))
    
    # 6. Final smoothing using EMA to reduce rank autocorrelation and turnover churn
    smoothed_signal = EMA(raw_signal * regime_gate, 10)

    # 7. Final cross-sectional normalization for the long-only book
    return RANK(smoothed_signal)