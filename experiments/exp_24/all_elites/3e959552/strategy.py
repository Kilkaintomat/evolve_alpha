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

    # 1. Microstructure: Normalized overnight gap signal captures jump risk
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Enhanced Liquidity: Amihud volatility-to-volume ratio used as a penalty
    # More robust to ruble-denominated shocks than spread approximations
    amihud = (ret.abs() / (val + 1e-9)).rolling(60, min_periods=20).mean()
    liquidity_factor = RANK(-amihud)

    # 4. Regime Filter: Market momentum sigmoid dampener to guard against systemic risk
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(10.0 * mkt_mom)

    # 5. Signal Synthesis: Combined trend, gap, and liquidity indicators
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * liquidity_factor)

    # 6. Beta Residualization: Neutralize market-beta influence to isolate stock-specific alpha
    beta = REGBETA(raw_signal, mkt_ret, 250)
    beta_neutral_signal = raw_signal - beta.shift(1) * mkt_ret

    # 7. Adaptive Smoothing: Extended decay windows (120d/60d) to reduce annual turnover and noise
    # Longer memory improves signal persistence and lowers transaction costs
    smoothed_signal = EMA(DECAYLINEAR(beta_neutral_signal, 120), 60) * regime_mask

    # 8. Volatility adjustment to normalize cross-sectional scale stability
    std_adj = ret.rolling(30, min_periods=10).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + RANK(std_adj))

    # Final cross-sectional rank for stable long-only book participation
    return RANK(final_signal)