from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Using a slightly wider clip to preserve more tail information while keeping noise manageable
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.92, 1.08)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Matching RSQUARE_T window to the 60-day parkinson volatility window
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Enhanced Liquidity: Corwin-Schultz spread with rank-normalized Amihud interaction
    # Rank-transforming Amihud prevents distribution skew from drowning out the spread signal
    gamma = np.log(high.rolling(2).max() / low.rolling(2).min())**2
    beta_cs = (np.log(high/low)**2).rolling(10).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    amihud = (np.log(high/low).abs() / (val + 1e-9))
    liquidity_factor = RANK(-spread * (1.0 + RANK(amihud)))

    # 4. Regime Filter: Volatility-adjusted market momentum dampener
    # Using tanh on Z-scored momentum for smooth state transitions rather than binary thresholds
    mkt_mom = mkt_ret.rolling(20).mean()
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * (mkt_mom / mkt_vol))

    # 5. Signal Synthesis: Combining components with liquidity focus
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * liquidity_factor)

    # 6. Smoothing: 252/504 decay to encourage rank persistence and lower turnover costs
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 252) + 0.5 * DECAYLINEAR(raw_signal, 504)) * regime_mask

    # 7. Volatility-of-Volatility Dampener: 60-day window for stability
    # Structural volatility regimes are better captured by the longer 60-day lookback
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    vol_of_vol = std_adj.rolling(60).std() / (std_adj + 1e-9)
    final_signal = smoothed_signal / (1.0 + RANK(vol_of_vol))

    # Return final ranking as the alpha factor
    return RANK(final_signal)