from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD, SHIFT, CORR
from seed_pools.ops import IMAX, IMIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map necessary inputs to wide frames
    c = panel['adj_close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    u = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure component: VWAP divergence captures intraday pressure
    # Pressure is normalized by price to make it scale-invariant
    pressure = (v - c) / c

    # 2. Liquidity weight: Use volume to dampen noise in illiquid names
    # Volatility normalization prevents high-vol regimes from distorting the ranking
    liq_adj = vol / (1 + TS_STD(c / SHIFT(c, 1), 20))

    # 3. Macro regime interaction with USDRUB trends
    # Capturing relationship between stock trends and FX volatility/direction
    macro_interaction = CORR(c / SHIFT(c, 5), u / SHIFT(u, 5), 20)

    # 4. Range-based component (Aroon-like proxy) for structural trendiness
    range_factor = (IMAX(h, 30) - IMIN(lo, 30)) / 30

    # 5. Combined Alpha: Structural trendiness conditioned by liquidity-adjusted pressure
    # Weighted by macro interaction to ensure regime-specific performance
    alpha = range_factor * pressure * macro_interaction * liq_adj

    # 6. Final Smoothing: EMA reduces turnover and improves RankIC stability
    # 5-day window strikes a balance between decay horizon and signal persistence
    return EMA(alpha, 5)