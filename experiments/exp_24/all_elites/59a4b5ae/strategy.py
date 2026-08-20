from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA, REGBETA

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

    # 2. Path Quality: Short-window trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(20, min_periods=5).mean()
    trend_consistency = RANK(RSQUARE_T(c, 20) / (parkinson + 1e-9))

    # 3. Microstructure: Short-window Amihud liquidity proxy
    amihud = (ret.abs() / (vol + 1e-9)).rolling(20).mean()
    liquidity_filter = 1.0 / (1.0 + amihud.rank(axis=1))

    # 4. Adaptive Regime Filter: Sigmoid market momentum dampener
    mkt_vol = TS_STD(mkt_ret, 20) + 1e-9
    mkt_mom = mkt_ret.rolling(5).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 5. Signal Synthesis: Balanced combination
    raw_signal = (0.4 * trend_consistency + 0.3 * micro_reversal + 0.3 * liquidity_filter)

    # 6. Beta-Orthogonalization: Explicitly remove market beta from the raw signal
    # This forces the signal to prioritize idiosyncratic alpha and reduces market-induced churn
    signal_beta = REGBETA(raw_signal, mkt_ret, 60)
    neutralized_signal = raw_signal - signal_beta.shift(1) * mkt_ret

    # 7. Smoothing: Use 180-day smoothing to drastically lower turnover penalty
    # This forces the strategy to focus on slower, more durable structural anomalies
    smoothed_signal = EMA(neutralized_signal, 180) * regime_mask

    # Final tail-risk normalization
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    return RANK(final_signal)