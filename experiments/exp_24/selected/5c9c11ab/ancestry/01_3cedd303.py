from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional calculation
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day window)
    # Trailing regression captures current systemic risk sensitivity
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity proxy: Corwin-Schultz spread estimator (simplified)
    # Uses the ratio of daily high/low to infer effective bid-ask spread liquidity
    spread = np.log(h / (l + 1e-9))
    liquidity_score = 1.0 / (1.0 + ZSCORE(spread.rolling(20).mean()))

    # 3. Dynamic Volatility Regime Gating (60-day window)
    # Suppress signal when volatility is high relative to its recent past
    vol = spread.rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol))

    # 4. Tail Risk Filter: Rolling distance-from-high
    # Avoid names in strong drawdowns to improve Martin ratio consistency
    dist_from_max = c / (TS_MAX(c, 60) + 1e-9)
    risk_filter = ZSCORE(dist_from_max)

    # 5. Signal Synthesis
    # Combine liquidity, volatility gating, and tail-risk filtering
    raw_signal = res_ret * liquidity_score * vol_dampener * (0.5 + 0.5 * risk_filter)

    # 6. Adaptive Smoothing (40-bar EMA)
    # Shorter window to reduce autocorrelation and improve responsiveness
    smoothed_trend = EMA(raw_signal, 40)

    # Final cross-sectional ranking
    return RANK(smoothed_trend)