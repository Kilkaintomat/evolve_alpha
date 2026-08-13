from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: Increased lookback window (120 to 180) to improve signal persistence 
    # and reduce turnover. Volume conviction uses a stable long-term mean ratio.
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 180) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 180)

    # 2. Refined Volatility and Liquidity Gate: Normalize Parkinson range by its own 
    # 180-day mean to capture relative (not just absolute) regime risk.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    rel_parkinson = parkinson / (parkinson.rolling(180).mean() + 1e-9)
    liq_ratio = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    # Penalize high vol-relative-to-trend and illiquid regimes non-linearly.
    vol_liq_gate = 1.0 / (1.0 + rel_parkinson + (1.0 / (liq_ratio + 1e-9)))

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy.
    # Strengthened weight to improve short-term mean-reverting alpha.
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Signal Synthesis: Combined with dynamic scaling via ZSCORE to ensure 
    # cross-sectional stability before ranking.
    raw_signal = (0.75 * ZSCORE(trend) - 0.35 * ZSCORE(micro_reversion)) * vol_liq_gate

    # 5. Return final cross-sectional rank for beta-neutral execution book.
    return RANK(raw_signal)