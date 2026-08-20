from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional alignment and signal processing
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    t = panel['turnover'].unstack('secid')

    # 1. Microstructure: Range position scaled by turnover to filter low-conviction signals
    range_pos = (c - l) / (h - l + 1e-9)
    # Weight signal by conviction to remove noise in illiquid names
    conviction_signal = ZSCORE(range_pos) * ZSCORE(t.rolling(20).mean())

    # 2. Residual Performance: Capture idiosyncratic alpha via 30-day beta-neutralization
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Volatility-Term Structure: Parkinson range ratio as a dynamic risk throttle
    # Ratio of short-term (10d) to long-term (60d) volatility creates a regime-aware scaler
    p_vol_short = (np.log(h / (l + 1e-9))**2).rolling(10).mean()
    p_vol_long = (np.log(h / (l + 1e-9))**2).rolling(60).mean()
    vol_throttle = 1.0 / (1.0 + ZSCORE(p_vol_short / (p_vol_long + 1e-9) - 1))

    # 4. Signal Synthesis: Combine momentum residual, microstructure, and volatility throttle
    # Multiplicative interaction ensures signal is suppressed during high-vol/low-conviction regimes
    raw_signal = (res_ret + 0.5 * conviction_signal) * vol_throttle

    # 5. Smoothing: Use DECAYLINEAR to prioritize recent information while curbing churn
    # This reduces signal turnover compared to raw EMA, improving fitness-regularizer balance
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Return final cross-sectional rank for long-only book participation
    return RANK(smoothed)