from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-close divergence (fast liquidity pressure signal)
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0

    # 2. Parkinson volatility: Intraday dispersion, smoothed to 126 days to reduce noise
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 126)

    # 3. Residual Momentum: Idiosyncratic skill; 126-day window for stability/lower churn
    beta = REGBETA(ret, mkt, 126)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 126)

    # 4. Macro-regime filter: Reduce signal strength during higher macro-volatility periods
    # Using rolling std deviation of USDRUB to identify macro instability
    macro_vol = TS_STD(usdrub, 30)
    regime_filter = 1.0 / (1.0 + macro_vol / (macro_vol.rolling(252).mean() + 1e-9))

    # 5. Liquidity Filter: Exclude names with bottom-median turnover (tightened from 0.2 to 0.5)
    # Reduces noise impact from illiquid names that cause rank instability
    liq_filter = (turnover > turnover.rolling(60).quantile(0.5)).astype(float)

    # 6. Integrated Alpha Construction: Combine momentum and divergence, scaled by volatility
    # Apply liquidity and regime filters to the alpha composite
    raw_signal = (momentum - vwap_divergence) * regime_filter * liq_filter
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Final cross-sectional normalization using RANK to limit outlier impact on churn
    return RANK(scaled_signal)