from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime Indicator: Smoothed trend using tanh to prevent regime noise
    # Extended window to 180d to capture structural rather than tactical pivots
    usd_smooth = np.tanh(usdrub.diff(180) / (usdrub.rolling(180).std() + 1e-9))
    oil_smooth = np.tanh(brent.diff(180) / (brent.rolling(180).std() + 1e-9))
    macro_regime = (usd_smooth + oil_smooth) / 2.0

    # 2. Beta-Neutral Momentum: Persistence-focused alpha
    # Neutralize market movement to extract genuine cross-sectional trend
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 3. Microstructure Anomaly: Corwin-Schultz proxy for liquidity friction
    # Target microstructure stress which often precedes volatility regime shifts
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    micro_friction = RANK(EMA(hl_ratio, 20))

    # 4. Liquidity-weighted Volume Trend to identify institutional accumulation
    # Use volume relative to a long-term baseline to ensure it's a trend-following signal
    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))

    # 5. Composite Construction: Blend Alpha and Microstructure Quality
    # Weight factors independently to limit crowding, dampening by macro regime
    alpha_core = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * micro_friction)
    raw_signal = alpha_core * (1.0 + macro_regime)

    # 6. Final Ranking: Continuous cross-sectional ordering
    # The rank ensures stable, actionable cross-sectional signal for long-only book
    return RANK(raw_signal)