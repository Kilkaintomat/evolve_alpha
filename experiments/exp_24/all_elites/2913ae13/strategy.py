from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking features for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Captured as z-scored log returns to remove scale bias
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Volatility-normalized trend consistency
    # Using 60-day range-based Parkinson vol to penalize noisy trending stocks
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = ZSCORE(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity: Abnormal turnover to capture momentum shocks
    # Normalizing turnover against its own recent mean
    abnormal_turnover = ZSCORE(turnover / (turnover.rolling(20).mean() + 1e-9))

    # 4. Macro Regime Filter: Multi-factor USDRUB and Market trend
    # Using cross-asset trends to anchor the signal to broader economic regimes
    mkt_trend = EMA(mkt_ret, 60)
    fx_trend = EMA(usdrub.pct_change(10), 60)
    regime_mask = np.tanh(mkt_trend * 3.0 + fx_trend * 2.0)

    # 5. Signal Synthesis: Combined components with component-wise normalization
    # Using ZSCORE on each part to ensure equal weight in the final ranking
    raw_signal = (0.4 * trend_consistency + 0.3 * abnormal_turnover + 0.3 * overnight_gap)
    
    # 6. Multi-Stage Smoothing: Higher decay to reduce signal churn
    # Lower turnover directly improves fitness via the 0.0025 penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 378) * regime_mask
    
    # 7. Final Volatility Dampening
    # Reducing the weight of high-volatility names that fail periodically
    std_adj = ret.rolling(60, min_periods=30).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + np.tanh(ZSCORE(std_adj)))
    
    # Return final ranking as the alpha factor
    return RANK(final_signal)