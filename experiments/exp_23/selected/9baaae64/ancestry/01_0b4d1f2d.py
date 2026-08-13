from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-close divergence (liquidity pressure proxy)
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0

    # 2. Parkinson volatility: Intraday dispersion proxy, smoothed to 60 days to reduce noise impact
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)

    # 3. Residual Momentum: Idiosyncratic skill; 60-day window for stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Macro-regime filter: Reduce signal strength during high macro-volatility periods
    # Using rolling standard deviation of USDRUB to identify macro instability
    macro_vol = TS_STD(usdrub, 30)
    regime_filter = 1.0 / (1.0 + macro_vol / (macro_vol.rolling(252).mean() + 1e-9))

    # 5. Liquidity Filter: Exclude names with bottom-quintile turnover
    # Prevents trading in names where slippage is highest
    liq_filter = (turnover > turnover.rolling(60).quantile(0.2)).astype(float)

    # 6. Integrated Alpha Construction: Combine signals and scale by volatility
    # Apply liquidity and regime filters to the raw signal composite
    raw_signal = (momentum - vwap_divergence) * regime_filter * liq_filter
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Final cross-sectional normalization ensures robust ranking
    return ZSCORE(scaled_signal)