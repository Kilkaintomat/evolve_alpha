from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Gate: Modulate signal intensity based on FX/Commodity trends
    # Prevents signal divergence during macro-driven shifts
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    br_trend = (brent / brent.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs() + br_trend.abs()).clip(0, 1)

    # 2. Vol-Adjusted Momentum: 20-day decay window for high-frequency agility
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 20) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 20)

    # 3. Microstructure Alpha: Overnight gap vs Intraday Drift
    # Capturing overnight inefficiency and subsequent reversal vs vwap
    gap = (open_p / close_prev) - 1.0
    drift = (close / vwap) - 1.0
    micro = gap - drift

    # 4. Liquidity Gate: Normalized Corwin-Schultz Spread Proxy
    # Uses ZSCORE to normalize liquidity impact across the cross-section
    log_hl = np.log((high / low).clip(1e-9, None))
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    liquidity_gate = 1.0 / (1.0 + ZSCORE(spread).clip(0, None))

    # 5. Signal Synthesis: Combining alpha sources with macro modulation
    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(micro)) * liquidity_gate * macro_mod

    # 6. Adaptive Smoothing: Volatility-scaled signal filter
    # Dynamic EMA window (10 to 30) based on volatility to manage churn
    vol_regime = TS_STD(ret, 20)
    smoothing_span = 10 + 20 * RANK(vol_regime)
    
    # Final ranked signal output
    return RANK(EMA(raw_signal, 15))