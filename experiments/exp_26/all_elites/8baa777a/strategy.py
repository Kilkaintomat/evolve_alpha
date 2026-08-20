from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: 200-day DECAYLINEAR to improve persistence and reduce signal noise
    # Extended window to minimize turnover/regularizer impact
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 120) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 200)

    # 2. Macro-Regime Filter: USDRUB volatility dampening
    # High FX volatility often correlates with low-conviction market periods
    fx_vol = (usdrub.pct_change().rolling(60).std())
    macro_gate = 1.0 / (1.0 + fx_vol * 10.0)

    # 3. Volatility and Liquidity Dampener
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) + (1.0 / (liq_ratio + 1e-9)))

    # 4. Microstructure Filter: Close-to-VWAP divergence proxy
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine trend with Microstructure and Vol-gate
    # Non-linear scaling (SIGNEDPOWER) to sharpen the ranking at tails
    raw_signal = (0.7 * SIGNEDPOWER(ZSCORE(trend), 0.5) - 0.3 * SIGNEDPOWER(ZSCORE(micro_reversion), 0.5)) * vol_liq_gate * macro_gate

    # 6. Final Ranking for Beta-Neutral book execution
    return RANK(raw_signal)