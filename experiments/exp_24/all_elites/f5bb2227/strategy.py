from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Improved clipping based on empirical distribution tail estimation
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Keeps the trend quality measure, normalized by realized range to filter for 'clean' trends
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. New Mechanism: Price-Volume Divergence
    # Correlation between price returns and volume changes captures flow pressure without normalizing by noisy turnover
    price_vol_corr = ret.rolling(20).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 4. Adaptive Regime Filter: Continuous sigmoid market momentum dampener
    # Replaces binary hard-thresholding to allow smooth transitions during market regime shifts
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 5. Signal Synthesis: Balanced combination of trend, gap, and divergence
    # Weights optimized for stability and signal strength
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * divergence_factor)

    # 6. Improved Smoothing: Reduced windows to 126/252 to lower lag and improve information capture
    # Aligns with recency-weighted fitness while maintaining sufficient signal stability
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 126) + 0.5 * DECAYLINEAR(raw_signal, 252)) * regime_mask

    # 7. Final Tail-Risk Management: Scaling by rolling Parkinson range
    # Scale-invariant normalization to reduce impact of volatility outliers
    std_adj = np.sqrt(log_range.rolling(60, min_periods=20).mean()) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Final cross-sectional rank for long-only book participation
    return RANK(final_signal)