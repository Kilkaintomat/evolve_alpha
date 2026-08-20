from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure Friction: Amihud ratio (rolling 20-bar volatility/liquidity proxy)
    # Captures price impact per unit of dollar turnover; serves as a liquidity-risk factor
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).mean()

    # 2. Normalized Overnight Gap: Captures sentiment relative to daily intraday volatility
    # Prevents extreme gap days from dominating the signal
    daily_range = (high - low) / (c + 1e-6)
    gap = ((o / prev_c) - 1.0) / (daily_range + 1e-3)

    # 3. Macro Trend: Brent return trend (EMA 60) for regime awareness
    brent_ret = (brent / brent.shift(1)) - 1.0
    brent_trend = EMA(brent_ret, span=60)

    # 4. Liquidity-weighted Institutional Flow: Rank-based conviction
    # Using CORR between ret and volume to identify trend persistence
    flow_conviction = CORR(ret, v, 60)

    # 5. Composite Alpha: Interaction of gap, flow, and liquidity risk
    # Multiplied by brent_trend to gate regime-sensitive performance
    vol_norm = TS_STD(ret, 60) + 1e-6
    raw_signal = (gap * flow_conviction * brent_trend) / (amihud * vol_norm + 1e-6)

    # 6. Long-Horizon Smoothing: 180-bar EMA to force low turnover
    # This increases signal persistence to help satisfy the turnover regularizer constraint
    smoothed_alpha = EMA(raw_signal, span=180)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)