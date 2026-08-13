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
    # Use 5-day window for microstructure mean-reversion
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))
    intraday_ret = np.log(c / (o + 1e-9))
    micro_reversal = RANK(-overnight_gap.rolling(5).corr(intraday_ret.shift(1)))

    # 2. Path Quality: Trend consistency normalized by rolling Parkinson range
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(20, min_periods=5).mean()
    trend_consistency = RANK(RSQUARE_T(c, 20) / (parkinson + 1e-9))

    # 3. Microstructure: Liquidity filter using Amihud proxy
    amihud = (ret.abs() / (vol + 1e-9)).rolling(20).mean()
    liquidity_filter = 1.0 - RANK(amihud)

    # 4. Adaptive Regime Filter: Market momentum dampening
    mkt_vol = TS_STD(mkt_ret, 20) + 1e-9
    mkt_mom = mkt_ret.rolling(5).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 5. Signal Synthesis: Combine signals with liquidity and trend factors
    raw_signal = (0.4 * trend_consistency + 0.3 * micro_reversal + 0.3 * liquidity_filter)

    # 6. Beta-Orthogonalization: Use 252-day window for stable idiosyncratic alpha
    # Longer window prevents churn from short-term beta variation
    signal_beta = REGBETA(raw_signal, mkt_ret, 252)
    neutralized_signal = raw_signal - signal_beta.shift(1) * mkt_ret

    # 7. Smoothing: Use 180-day EMA to lower turnover and improve consistency
    smoothed_signal = EMA(neutralized_signal, 180) * regime_mask

    # 8. Normalization: Apply ZSCORE to prevent outlier weights instead of direct volatility scaling
    final_signal = ZSCORE(smoothed_signal)

    return RANK(final_signal)