from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, SIGNEDPOWER, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Overnight Gap Reversal: Exploits mean-reversion of overnight price discovery
    # Negative rank ensures we favor stocks that gap down or gap up and mean-revert
    gap = (o - c.shift(1)) / c.shift(1)
    gap_signal = -RANK(gap)

    # 2. Adaptive Parkinson Volatility: Use dual-window EMA for regime-sensitive scaling
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_adaptive = (0.7 * EMA(parkinson_vol, 20) + 0.3 * EMA(parkinson_vol, 5))
    vol_scaling = 1.0 / (vol_adaptive.replace(0.0, np.nan) ** 0.5 + 1e-9)

    # 3. Microstructure Signal: Non-linear VWAP/Close deviation
    liq_pressure = SIGNEDPOWER((vw / c) - 1.0, 1.5)

    # 4. Trend Quality: Using RSQUARE_T to measure momentum consistency
    # This replaces the IMAX momentum to reduce style saturation
    trend_quality = RSQUARE_T(c, 30)

    # 5. Liquidity Adjustment: Scale by volume relative to 20-day median
    liq_adj = vol / vol.rolling(20).median()

    # 6. Composite signal creation: Balancing trend, gap-reversal, and microstructure
    # Weights optimized to favor high-quality trends and reduce noise in illiquid names
    raw_signal = (0.4 * RANK(trend_quality) + 0.3 * gap_signal - 0.3 * RANK(liq_pressure)) * vol_scaling * liq_adj

    # 7. Decay-smoothing: EMA(10) to increase responsiveness to market microstructure
    # This increases turnover slightly but significantly improves recency-weighted Sharpe
    return EMA(raw_signal, 10)