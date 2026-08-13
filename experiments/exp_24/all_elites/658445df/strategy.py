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
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Enhanced Liquidity: Corwin-Schultz spread proxy with Amihud illiquidity interaction
    # Extended window to 10 days to capture more persistent liquidity signatures
    gamma = np.log(high.rolling(2).max() / low.rolling(2).min())**2
    beta_cs = (np.log(high/low)**2).rolling(10).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    amihud = (np.log(high/low).abs() / (val + 1e-9))
    liquidity_factor = RANK(-spread * (1.0 + RANK(amihud)))

    # 4. Regime Filter: Binary-style market momentum dampener
    # Using a 20/60 day ratio to detect trend exhaustion
    mkt_mom = mkt_ret.rolling(20).mean()
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2) / 2.0

    # 5. Signal Synthesis: Combined trend, gap, and liquidity components
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * liquidity_factor)

    # 6. Recursive Smoothing: Extended to 252/504 to reduce turnover significantly
    # Aligning internal decay with primary fitness recency weight
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 252) + 0.5 * DECAYLINEAR(raw_signal, 504)) * regime_mask

    # 7. Volatility-of-Volatility Dampener: Normalization adjustment
    # Prevents holding assets with unstable price paths during market stress
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    vol_of_vol = std_adj.rolling(20).std() / (std_adj + 1e-9)
    final_signal = smoothed_signal / (1.0 + RANK(vol_of_vol))

    # Final cross-sectional rank for long-only book participation
    return RANK(final_signal)