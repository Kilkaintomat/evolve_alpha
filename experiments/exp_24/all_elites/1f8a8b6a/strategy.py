from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Using ZSCORE helps center the signal cross-sectionally every bar
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Corwin-Schultz Spread Proxy: Microstructure friction estimation
    # Reactive 5-bar window captures rapid liquidity changes better than 20-bar
    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
    cs_spread = hl_ratio.rolling(5).mean()

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # Using RSQUARE_T to penalize non-linear/choppy paths
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Conditioned Momentum + Liquidity Beta
    # Interaction of abnormal turnover with market-turnover correlation
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
    liq_beta = TS_CORR(turnover, mkt_ret, 60)
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover) * RANK(-cs_spread) * RANK(-liq_beta)

    # 5. Adaptive Regime Filter: Smoothed transition for stability
    # Smoothed z-score transition prevents binary signal drops
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_z = (mkt_ret.rolling(60).mean() / mkt_vol).clip(-2, 2)
    regime_mask = (mkt_z).rolling(5).mean()

    # 6. Signal Synthesis: Combined microstructure and momentum
    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask
    
    # 7. Volatility adjustment: Standardized ZSCORE-based dampening to manage MDD
    std_adj = ret.rolling(60, min_periods=30).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 5))
    
    return RANK(final_signal)