from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Using ZSCORE for better sensitivity and capturing opening momentum
    overnight_gap = RANK(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Beta Residualization: Neutralize market beta for purer idiosyncratic alpha
    # Window of 120 days for stable regime estimation
    beta = REGBETA(ret, mkt_ret, 120)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 3. Dynamic Volatility-Liquidity Dampener
    # Combine Parkinson range vol and abnormal turnover to identify high-risk periods
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60).mean()
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
    vol_dampener = 1.0 / (1.0 + RANK(parkinson) + RANK(abnormal_turnover))

    # 4. Macro Regime Filter: Use USDRUB trend to modulate exposure
    # USDRUB trend represents macro distress more cleanly than market vol
    macro_trend = (usdrub - usdrub.rolling(60).mean()) / (usdrub.rolling(60).std() + 1e-9)
    regime_mask = 1.0 - RANK(macro_trend.abs())

    # 5. Signal Synthesis
    # Combine idiosyncratic residual, turnover, and gap-based alpha
    raw_signal = (0.3 * RANK(res_ret) + 0.3 * RANK(abnormal_turnover) + 0.4 * overnight_gap) * vol_dampener

    # 6. Recursive Smoothing
    # Longer windows enforce persistence and reduce turnover cost
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 360) + 0.5 * DECAYLINEAR(raw_signal, 720)) * regime_mask

    # Final cross-sectional rank for stable long-only construction
    return RANK(smoothed_signal)