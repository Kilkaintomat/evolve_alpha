from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for wide-format operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Overnight gap vs. yesterday intraday correlation
    # Capture mean-reversion in microstructure order flows
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))
    intraday_ret = np.log(c / (o + 1e-9))
    micro_reversal = RANK(-overnight_gap.rolling(5).corr(intraday_ret.shift(1)))

    # 2. Path Quality: Short-window trend consistency to match alpha decay
    # Using 20-day window to capture faster trends
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(20, min_periods=5).mean()
    trend_consistency = RANK(RSQUARE_T(c, 20) / (parkinson + 1e-9))

    # 3. Microstructure: Short-window Amihud liquidity proxy
    # Using 20-day mean to capture current market liquidity conditions
    amihud = (ret.abs() / (vol + 1e-9)).rolling(20).mean()
    liquidity_filter = 1.0 / (1.0 + amihud.rank(axis=1))

    # 4. Adaptive Regime Filter: Sigmoid market momentum dampener
    # Standardized by 20-day lookback for quicker adaptation
    mkt_vol = TS_STD(mkt_ret, 20) + 1e-9
    mkt_mom = mkt_ret.rolling(5).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 5. Signal Synthesis: Balanced combination of trend, reversal, and liquidity
    raw_signal = (0.4 * trend_consistency + 0.3 * micro_reversal + 0.3 * liquidity_filter)

    # 6. Smoothing: Use 90-day DECAYLINEAR for responsiveness to match decay profile
    smoothed_signal = DECAYLINEAR(raw_signal, 90) * regime_mask

    # Final Tail-Risk Management: Normalize by Parkinson volatility
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    return RANK(final_signal)