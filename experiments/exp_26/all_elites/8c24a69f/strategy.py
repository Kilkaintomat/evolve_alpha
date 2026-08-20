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
    
    # 1. Faster Trend Momentum: Shortened decay window to 45 days to align with info horizon
    vol_adj_ret = ret / (TS_STD(ret, 40) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 40) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 45)

    # 2. Intraday Pressure: Capturing microstructure friction with overnight and vwap drift
    overnight_gap = (open_p / close_prev) - 1.0
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - micro_reversion

    # 3. Volume-Price Flow: Divergence between price and volume-weighted price
    # Used to introduce a distinct signal source reducing style correlation
    vol_price_flow = (vwap / (close + 1e-9)) - 1.0

    # 4. Microstructure Gate: Corwin-Schultz Spread Proxy
    log_hl = np.log(high / (low + 1e-9))
    spread = (TS_MEAN(log_hl, 2) - np.log(TS_MAX(high, 2) / TS_MIN(low + 1e-9, 2) + 1e-9)) / 3.0
    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 5. Signal Synthesis: Blend components using ZSCORE to prevent outlier dominance
    # Dynamic weighting across trend, pressure, and flow to improve alpha signal
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(intraday_pressure) + 0.3 * ZSCORE(vol_price_flow)) * liquidity_gate

    # 6. Smoothing: Use 20-day DECAYLINEAR to improve stability and reduce churn
    # Replaces aggressive EMA(12) to match information decay observed in lineage
    return RANK(DECAYLINEAR(raw_signal, 20))