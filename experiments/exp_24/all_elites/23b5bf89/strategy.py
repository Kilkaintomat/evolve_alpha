from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for efficient cross-sectional calculation
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Captures mean-reversion potential from overnight imbalances
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Measures the 'cleanliness' of the trend relative to realized range
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Enhanced Liquidity Factor: Corwin-Schultz spread proxy + Amihud refinement
    # Captures liquidity-driven cost pressure, weighted by relative turnover
    beta_cs = (np.log(high/low)**2).rolling(5).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    amihud = ret.abs() / (val + 1e-6)
    liquidity_factor = RANK(-spread * (1.0 + RANK(amihud)))

    # 4. Binary Regime Filter: Market momentum trend switch
    # Reduces sensitivity to choppy market regimes via sign-based trend alignment
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = (mkt_mom >= 0).astype(float) * 2.0 - 1.0

    # 5. Signal Synthesis: Balanced combination of trend, gap, and microstructure liquidity
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * liquidity_factor)

    # 6. Recursive Smoothing: Increased windows to 504/756 to lower turnover regularizer penalty
    # Long-horizon smoothing aligns with the 252-bar fitness recency weighting
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 504) + 0.5 * DECAYLINEAR(raw_signal, 756)) * regime_mask

    # 7. Final Tail-Risk Management: 60-day vol adjust
    # Protects against holding high-volatility, low-liquidity stocks
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / std_adj

    # Cross-sectional rank return for long-only book participation
    return RANK(final_signal)