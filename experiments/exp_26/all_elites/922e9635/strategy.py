from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Volatility Term Structure: penalize names with sudden instability
    # Comparing volatility profiles helps identify systemic risk exposure before it fully materializes
    short_vol = TS_STD(ret, 10)
    long_vol = TS_STD(ret, 60)
    vol_term_structure = short_vol / (long_vol + 1e-9)

    # 2. Corwin-Schultz Spread Proxy: captures microstructure friction more reliably than Amihud
    # Using high/low ratios over a 2-day window as a proxy for bid-ask spread
    high_2 = TS_MAX(high, 2)
    low_2 = TS_MIN(low, 2)
    spread_proxy = (np.log(high_2 / low_2))**2
    liquidity_gate = 1.0 / (1.0 + RANK(EMA(spread_proxy, 20)))

    # 3. Momentum Component: Institutional trend with volatility normalization
    # Using 90-day decay for stable signal capturing
    vol_adj_ret = ret / (long_vol + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 90)

    # 4. Intraday Pressure: Microstructure-driven mean reversion
    overnight_gap = (open_p / close_prev) - 1.0
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - micro_reversion

    # 5. Signal Synthesis: Combine normalized components
    # Volatility term structure penalizes unstable names, liquidity gate enforces execution quality
    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(intraday_pressure)) * liquidity_gate / (1.0 + RANK(vol_term_structure))

    # 6. Adaptive Smoothing: responsive decay ensures lower churn while retaining signal freshness
    return RANK(EMA(raw_signal, 10))