from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Overnight gap signal, normalized cross-sectionally
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity: Corwin-Schultz proxy for execution spread
    beta_cs = (np.log(high / (low + 1e-9))**2).rolling(20).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    liquidity_factor = RANK(-spread)

    # 4. Lead-lag: Sensitivity to lagged market returns
    # Captured via beta of the return to market return lagged by one step
    lead_lag = REGBETA(ret, mkt_ret.shift(1), 60)

    # 5. Regime Filter: Market momentum scaled by volatility
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2) / 2.0

    # 6. Synthesis: Combine structural signals with lead-lag component
    raw_signal = (0.2 * trend_consistency + 0.2 * overnight_gap + 0.2 * liquidity_factor + 0.4 * RANK(lead_lag))

    # 7. Smoothing: Optimized 90-day DecyLinear to reduce churn while keeping persistence
    smoothed_signal = DECAYLINEAR(raw_signal, 90) * regime_mask

    # 8. Adaptive Risk Management: Power-based dampener to soften drawdown impact
    rolling_max = c.rolling(60).max() + 1e-9
    drawdown = (c - rolling_max) / rolling_max
    # Dampen based on squared drawdown to allow minor noise but penalize large losses
    final_signal = smoothed_signal * (1.0 + np.sign(drawdown) * (drawdown**2))

    return RANK(final_signal)