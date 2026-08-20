from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional analysis
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure Signal: Normalized overnight gap signal
    # Filtering for liquidity-stable gap behavior with clipping
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Using Parkinson range to filter for 'clean' trends less sensitive to daily vol spikes
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. New Mechanism: Amihud Liquidity Factor to prioritize high-conviction flow
    # Lower Amihud scores indicate lower price impact per unit of ruble traded
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    liquidity_filter = RANK(-amihud)

    # 4. Adaptive Regime Filter: Continuous sigmoid market momentum dampener
    # Prevents participation during high-volatility market crashes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 5. Signal Synthesis: Balanced combination of trend, gap, and liquidity quality
    # Weights optimized for structural stability rather than raw momentum speed
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * liquidity_filter)

    # 6. Improved Smoothing: Lengthened horizon to 252/504 to reduce turnover
    # Longer decay windows (252/504) significantly lower signal turnover costs
    smoothed_signal = (0.5 * EMA(raw_signal, 252) + 0.5 * EMA(raw_signal, 504)) * regime_mask

    # 7. Final Tail-Risk Management: Scale-Invariant Normalization
    # Division by parkinson range prevents volatility clusters from biasing ranks
    std_adj = np.sqrt(log_range.rolling(60, min_periods=20).mean()) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return final cross-sectional rank
    return RANK(final_signal)