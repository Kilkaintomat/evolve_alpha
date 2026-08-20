from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Z-scoring captures relative gaps to avoid bias from absolute price variations
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Uses range to filter for 'clean' trends less sensitive to overnight gaps
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Price-Volume Divergence: Identification of liquidity-pressure exhaustion
    price_vol_corr = ret.rolling(60).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 4. Mechanism Expansion: Amihud Liquidity Factor to penalize noisier, less liquid names
    # High Amihud indicates low liquidity quality, which we use to dampen signals
    amihud = (ret.abs() / (val + 1e-9)).rolling(252).mean()
    liquidity_filter = 1.0 / (1.0 + amihud.rank(axis=1))

    # 5. Adaptive Regime Filter: Incorporating exogenous USDRUB macro trend stability
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    fx_vol = TS_STD(usdrub.pct_change(1), 60) + 1e-9
    regime_mask = np.tanh(2.0 * (mkt_ret.rolling(20).mean() / mkt_vol) - (fx_vol * 10))

    # 6. Signal Synthesis: Combining trend, gap, divergence, and liquidity quality
    raw_signal = (0.3 * trend_consistency + 0.25 * overnight_gap + 0.25 * divergence_factor + 0.2 * liquidity_filter)

    # 7. Smoothing: Using extended EMA to reduce churn and turnover
    # Longer EMA smoothing helps keep Rank Autocorrelation high, reducing turnover_reg
    smoothed_signal = EMA(raw_signal, 126) * regime_mask

    # Final Tail-Risk Management: Scaling by rolling Parkinson range
    # Scale-invariant normalization to reduce impact of volatility outliers
    std_adj = np.sqrt(log_range.rolling(60, min_periods=20).mean()) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Rank to ensure consistent book participation
    return RANK(final_signal)