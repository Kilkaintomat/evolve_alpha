from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for wide format operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity anomaly
    # Using log price range squared as a stable proxy for bid-ask spread
    hl_ratio = np.log(h / (l + 1e-9)) ** 2
    liquidity_spread = hl_ratio.rolling(60).mean()

    # 2. Path Quality: Distance to 252-day high to capture long-term trends
    # Divergence from rolling high acts as a structural momentum component
    dist_to_high = (c / (TS_MAX(h, 252) + 1e-9)) - 1.0

    # 3. Macro Filter: Simple momentum regime based on market return
    # Dampens signal in declining regimes to improve beta-neutral book performance
    mkt_trend = np.sign(EMA(mkt, 60) - EMA(mkt, 252))

    # 4. Signal Construction: Integrating microstructure and path quality
    # Combine reversal-like spread signal with trend-following path signal
    raw_signal = (-1.0 * RANK(liquidity_spread)) + (0.5 * RANK(dist_to_high))
    filtered_signal = raw_signal * mkt_trend

    # 5. Beta Neutralization: Single-window residual alpha to prevent overfitting
    # Using a moderate 120-day window to balance stability and responsiveness
    beta = REGBETA(filtered_signal, mkt, 120)
    res_alpha = filtered_signal - (beta.shift(1) * mkt)

    # 6. Persistence Smoothing: Reduce EMA window to 40 to decrease lag
    # Faster adaptation to recent regimes improves RankICIR while maintaining manageable turnover
    smoothed = EMA(RANK(res_alpha), 40)

    # Final cross-sectional rank for stable long-only construction
    return RANK(smoothed)