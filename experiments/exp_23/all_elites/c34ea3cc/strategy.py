from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional pressure component
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)

    # 2. Adaptive Parkinson range for dynamic volatility capture
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)

    # 3. Residual Momentum with 360-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)

    # 4. Market Lead-Lag Effect: Stabilized with 60-day window
    mkt_lag = mkt.shift(1)
    lead_lag = REGBETA(ret, mkt_lag, 60)

    # 5. Regime filter: Gate signal intensity by recent market volatility
    mkt_vol = mkt.rolling(60).std()
    regime_gate = 1.0 / (mkt_vol.rolling(60).mean() + 1e-6)

    # 6. Combined signal with rank-transformed microstructure friction
    # Replaced Amihud shock with ZSCORE(price_imbalance) to stabilize cross-section
    raw_signal = (momentum - 0.2 * RANK(price_imbalance)) * (1.0 + 0.5 * lead_lag) * regime_gate

    # 7. Volatility normalization using rank to bound the signal space
    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)

    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal)