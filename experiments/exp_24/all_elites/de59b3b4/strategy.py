from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for wide-format operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Overnight-Intraday decomposition
    # Correlating gap with prior intraday move (open-to-close) captures reversal patterns
    prev_c = c.shift(1)
    overnight_gap = np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05))
    intraday_ret = np.log((c / (o + 1e-9)).clip(0.95, 1.05))
    gap_signal = ZSCORE(overnight_gap * intraday_ret.shift(1))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Shortened window to 20 days to improve sensitivity to recent shifts
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(20, min_periods=5).mean()
    trend_consistency = RANK(RSQUARE_T(c, 20) / (parkinson + 1e-9))

    # 3. Microstructure: Amihud liquidity proxy (20-day window)
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
    liquidity_filter = 1.0 / (1.0 + amihud.rank(axis=1))

    # 4. Price-Volume Divergence
    # 20-day window to reduce noise
    price_vol_corr = ret.rolling(20).corr(val.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 5. Adaptive Regime Filter: Sigmoid market momentum dampener
    # Uses tanh to provide smooth transitions during market regime shifts
    mkt_vol = TS_STD(mkt_ret, 20) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 6. Signal Synthesis: Balanced combination
    raw_signal = (0.4 * trend_consistency + 0.3 * gap_signal + 0.3 * divergence_factor)

    # 7. Smoothing: Use 60-day DECAYLINEAR for better alignment with decay horizon
    smoothed_signal = DECAYLINEAR(raw_signal * liquidity_filter, 60) * regime_mask

    # Final Tail-Risk Management: Normalize by Parkinson volatility
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Rank to ensure consistent book participation
    return RANK(final_signal)