from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Residualization: Beta-neutral idiosyncratic returns (252-day)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Risk Control: Parkinson volatility (20-day) clipped to prevent outlier noise
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().clip(0.0001, 1.0)

    # 3. Microstructure: VWAP-Close pressure ratio; captures intraday institutional flow
    vwap = panel['vwap'].unstack('secid')
    intraday_pressure = (c - vwap) / (c + 1e-9)

    # 4. Contextual Interaction: Dividend yield interacting with overnight price gaps
    gap = np.log(o / (c_prev + 1e-9))
    div_gap_signal = div_yield * ZSCORE(gap)

    # 5. Signal Synthesis: Combining idiosyncratic skill, pressure, and div-gap context
    # Normalizing by Parkinson vol ensures risk-adjusted rank components
    raw_signal = (0.5 * ZSCORE(idiosyncratic_ret) + 
                  0.3 * ZSCORE(intraday_pressure) + 
                  0.2 * ZSCORE(div_gap_signal)) / (parkinson_vol + 1e-9)

    # 6. Adaptive Smoothing: Dual-stage decay to optimize information persistence vs. turnover
    # Blending 60d and 252d windows to minimize churn while retaining alpha signal
    sig_fast = DECAYLINEAR(raw_signal, 60)
    sig_slow = DECAYLINEAR(raw_signal, 252)
    smoothed_signal = 0.4 * sig_fast + 0.6 * sig_slow

    # Rank to yield consistent long-only cross-sectional signals
    return RANK(smoothed_signal)