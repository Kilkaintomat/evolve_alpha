from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Captures mean-reversion or momentum following overnight information flow
    prev_c = c.shift(1)
    overnight_gap = RANK(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Measures if the trend is supported by range-based price action
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity: VWAP-divergence captures intraday execution price pressure
    # Stocks trading significantly below VWAP often face selling pressure
    vwap_div = RANK(-(c / (vwap + 1e-9) - 1.0))

    # 4. Regime Filter: Market trend directional mask
    # Anchors the ranking strategy to the prevailing market regime
    mkt_trend = mkt_ret.rolling(60).mean()
    regime_mask = (mkt_trend > 0).astype(float) * 2.0 - 1.0

    # 5. Signal Synthesis
    # Multi-component blend of microstructure, trend, and execution pressure
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * vwap_div)

    # 6. Recursive Smoothing
    # Reduced windows (252, 378) to balance turnover penalty with signal freshness
    decayed = 0.5 * DECAYLINEAR(raw_signal, 252) + 0.5 * DECAYLINEAR(raw_signal, 378)
    smoothed_signal = EMA(decayed, 126) * regime_mask

    # 7. Volatility normalization to mitigate tail-risk in low-liquidity names
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / std_adj

    # Final cross-sectional rank for orderly participation
    return RANK(final_signal)