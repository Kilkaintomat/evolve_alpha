from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for wide-format operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Using clean range log-returns to identify sustainable trends
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: Amihud liquidity proxy
    # Conditioned by 60d mean to capture structural liquidity rather than ephemeral noise
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    liquidity_filter = 1.0 / (1.0 + amihud.rank(axis=1))

    # 4. New Mechanism: Price-Volume Divergence
    # Increased lookback to 60 days to reduce noise in correlation estimation
    price_vol_corr = ret.rolling(60).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 5. Adaptive Regime Filter: Sigmoid market momentum dampener
    # Uses tanh to provide smooth transitions during market regime shifts
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 6. Signal Synthesis: Balanced combination of trend, gap, and divergence
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * divergence_factor)

    # 7. Smoothing: Use 252-day EMA for long-term persistence, conditioned by liquidity
    # Reduces turnover significantly compared to shorter decay windows
    smoothed_signal = EMA(raw_signal * liquidity_filter, 252) * regime_mask

    # Final Tail-Risk Management: Normalize by Parkinson volatility
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    return RANK(final_signal)