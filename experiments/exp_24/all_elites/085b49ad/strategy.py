from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Multi-horizon Microstructure: Short-term (20) gap and Long-term (120) trend
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.98, 1.02)))

    # 2. Path Quality: Hybrid trend consistency (120) vs Reversal (20)
    log_range = np.log((high / (low + 1e-9)).clip(1, 5))**2
    parkinson = log_range.rolling(60).mean() # Dampened vol window for stability
    trend_consistency = RANK(RSQUARE_T(c, 120) / (parkinson + 1e-9))
    reversal_signal = RANK(-ret.rolling(20).mean()) # Capturing short term mean reversion

    # 3. Robust Liquidity: Replace exponential with RANK for outlier immunity
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).mean()
    liquidity_filter = RANK(-amihud) 

    # 4. Intraday Reversal: VWAP vs Close (20-day window for agility)
    vwap_deviation = RANK((vwap - c) / (c + 1e-9))

    # 5. Macro-Regime Mask: Market momentum + FX volatility interaction
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / (mkt_vol + fx_vol))

    # 6. Signal Synthesis: Balanced combination of short and long horizon factors
    # Weighted by horizon to prevent lag and increase info-density
    raw_signal = (0.2 * trend_consistency + 
                  0.25 * overnight_gap + 
                  0.25 * liquidity_filter + 
                  0.15 * vwap_deviation +
                  0.15 * reversal_signal)

    # 7. Adaptive Smoothing: DECAYLINEAR (80) reduces noise while maintaining responsiveness
    smoothed_signal = DECAYLINEAR(raw_signal, 80) * regime_mask

    # 8. Volatility adjustment: Standardize the final rank-space signal
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return final rank
    return RANK(final_signal)