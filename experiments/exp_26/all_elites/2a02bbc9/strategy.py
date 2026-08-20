from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for vectorized cross-sectional operations
    close = panel['close'].unstack('secid')
    low = panel['low'].unstack('secid')
    high = panel['high'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Residual return beta-neutralization to ensure stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Intraday price pressure (Microstructure reversal proxy)
    price_pressure = (close / (vwap + 1e-9)) - 1.0

    # 3. Adaptive volatility-regime gate: Parkinson range volatility
    # Replacing macro-FX gate with local volatility scaling to adapt to stress
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_gate = 1.0 / (1.0 + np.exp(10.0 * (TS_MEAN(parkinson, 20) - TS_MEAN(parkinson, 60))))

    # 4. Lead-Lag mechanism: Cross-sectional interaction with lagged market returns
    # Captures sensitivity to information dispersion
    lead_lag = residual_ret * mkt_ret.shift(1)

    # 5. Liquidity-adjusted volume conviction
    conviction = CORR(residual_ret, volume, 20)

    # 6. Hybrid Alpha Signal calculation
    # Aggregated signal components with dynamic regime gate
    raw_signal = (ZSCORE(price_pressure) + ZSCORE(lead_lag)) * conviction * vol_gate

    # 7. Smoothing with DECAYLINEAR (20-day window)
    # Reduced window size from 60 to 20 to improve signal responsiveness
    # while maintaining enough persistence to be tradeable.
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional normalization
    return ZSCORE(smoothed_signal)