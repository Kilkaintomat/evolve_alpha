from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure friction: Parkinson range / turnover interaction
    # Measures intraday price range relative to volume, proxy for execution stress
    parkinson = np.log(high / low)**2
    micro_friction = (parkinson / (turnover + 1e-9))

    # 2. Institutional pressure: VWAP divergence
    # Relative deviation from VWAP signals institutional liquidity-driven price movement
    vwap_spread = (close - vwap) / (vwap + 1e-9)

    # 3. Alpha formulation: Combine friction and pressure with non-linear power scaling
    # Signed power amplifies high-conviction signals and reduces noise in tails
    raw_alpha = SIGNEDPOWER(vwap_spread, 2) * RANK(micro_friction)

    # 4. Residualization: Isolate idiosyncratic component from beta
    # Use 60-day window to remain responsive to market regime shifts
    beta = REGBETA(ret, mkt, 60)
    resid_alpha = raw_alpha - (beta.shift(1) * mkt)

    # 5. Volatility Scaling: Normalize signals by local risk exposure
    # Using 20-day TS_STD to stabilize the signal against volatile periods
    vol_dampener = TS_STD(resid_alpha, 20)
    scaled_alpha = resid_alpha / (vol_dampener + 1e-9)

    # 6. Smoothing: Increase decay to 40 days to lower turnover
    # Aligns with structural information decay and reduces regularizer penalty
    smoothed = DECAYLINEAR(scaled_alpha, 40)

    # 7. Final Output: RANK-based consistency for cross-sectional superiority
    return RANK(smoothed)