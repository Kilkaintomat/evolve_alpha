from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, REGBETA, EMA, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence for liquidity pressure
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0

    # 2. Overnight Alpha: Gap signal (Open vs Previous Close) provides independent alpha
    # This captures overnight sentiment drift not correlated with intraday momentum
    gap = (open_p / close.shift(1)) - 1.0

    # 3. Parkinson volatility for risk-adjusted scaling
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)

    # 4. Residual Momentum: Idiosyncratic skill, 90-day window
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 5. Non-linear interaction: Only trust momentum when microstructure pressure is high
    # This filters momentum signals during low-conviction, noisy market states
    interacted_momentum = momentum * (np.abs(vwap_divergence) > vwap_divergence.rolling(20).std())

    # 6. Macro-regime filter: Reduce signal strength during periods of high USDRUB volatility
    # Adaptive thresholding helps avoid signal exposure during systemic FX shocks
    macro_vol = TS_STD(usdrub, 30)
    regime_filter = 1.0 / (1.0 + macro_vol / (macro_vol.rolling(60).mean() + 1e-9))

    # 7. Composite Signal: Combine momentum interactions and overnight gaps
    raw_signal = (interacted_momentum + 0.5 * gap - 0.3 * vwap_divergence) * regime_filter
    
    # 8. Volatility damping and final smoothing to suppress high-frequency churn
    # Smoothing with DECAYLINEAR reduces signal turnover effectively
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    final_signal = DECAYLINEAR(scaled_signal, 30)

    # 9. Final cross-sectional ranking ensures tail performance and robust book construction
    return RANK(final_signal)