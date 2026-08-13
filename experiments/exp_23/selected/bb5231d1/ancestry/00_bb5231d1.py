from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel metrics for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Faster Beta Estimation (40-day) to capture regime shifts
    beta = REGBETA(ret, mkt, 40)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Long-term trend signal to reduce turnover
    momentum = DECAYLINEAR(resid_ret, 90)

    # 3. Liquidity conviction: Z-score of abnormal volume to preserve intensity
    avg_vol = vol.rolling(60).mean()
    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-6))

    # 4. Cross-sectional lead-lag mechanism using lagged market sensitivity
    # Capture how the name reacts to the previous day's market move
    lagged_mkt = mkt.shift(1)
    lead_lag = ZSCORE(REGBETA(ret, lagged_mkt, 20))

    # 5. Volatility gate: Parkinson range to damp during turbulent regimes
    parkinson = np.log(high / (low + 1e-6))**2
    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))

    # 6. Composite Alpha: Combine momentum, lead-lag, and liquidity conviction
    # Weight factors to maintain low turnover while capturing distinct alpha sources
    raw_signal = (0.6 * RANK(momentum) + 0.2 * lead_lag + 0.2 * abnormal_vol) * vol_gate

    # 7. Final normalization for the long-only book harness
    return RANK(raw_signal)