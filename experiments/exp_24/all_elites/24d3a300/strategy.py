from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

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
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency (60-day window)
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Dynamic Liquidity: 20-day volatility-adjusted spread proxy
    beta_cs = (np.log(high/low)**2).rolling(20).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    amihud = ret.abs() / (val + 1e-6)
    liquidity_factor = RANK(-spread * (1.0 + RANK(amihud)))

    # 4. Drawdown-based Abstention: Filter stocks in peak-to-trough decline phases
    # Calculates distance from recent max to identify stocks under stress
    peak = c.rolling(126, min_periods=60).max()
    drawdown_filter = (c / (peak + 1e-9)).clip(0.7, 1.0)

    # 5. Regime Filter: Market momentum trend switch
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(10.0 * mkt_mom)

    # 6. Signal Synthesis: Combined components with lower frequency signal extraction
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * liquidity_factor)

    # 7. Low-Turnover Smoothing: Extended windows to reduce daily churn
    # Aligns signal decay with the 252-day recency weight to reduce regularizer cost
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 252) + 0.5 * DECAYLINEAR(raw_signal, 504)) * regime_mask

    # 8. Risk Management: Adjust for recent vol-of-vol, then apply drawdown filter
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = (smoothed_signal / std_adj) * drawdown_filter

    # Final cross-sectional rank for long-only book participation
    return RANK(final_signal)