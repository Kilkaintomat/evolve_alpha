from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity: Amihud ratio (monthly average)
    # Smoothed Amihud provides better liquidity filtering than Corwin-Schultz
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
    liquidity_factor = RANK(-amihud)

    # 4. Regime Filter: Smoother moving average cross filter
    # Avoids sharp discontinuities found in tanh-based filters
    mkt_mom = mkt_ret.rolling(60).mean() / (mkt_ret.rolling(60).std() + 1e-9)
    regime_mask = mkt_mom.clip(-1, 1)

    # 5. Signal Synthesis: Combined trend, gap, and liquidity indicators
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * liquidity_factor)

    # 6. Beta Residualization: Neutralize market-beta influence
    beta = REGBETA(raw_signal, mkt_ret, 250)
    beta_neutral_signal = raw_signal - beta.shift(1) * mkt_ret

    # 7. Adaptive Smoothing: Increased decay windows to 120/60 to reduce churn
    smoothed_signal = EMA(DECAYLINEAR(beta_neutral_signal, 120), 60) * regime_mask

    # 8. Volatility adjustment to manage scale stability
    std_adj = ret.rolling(30, min_periods=10).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + RANK(std_adj))

    # Final cross-sectional rank
    return RANK(final_signal)