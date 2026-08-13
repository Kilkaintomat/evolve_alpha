from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR for persistent, institutional conviction
    # Increased window to 120 days to reduce responsiveness and lower signal turnover
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Volatility Dampener: Parkinson range with non-linear power-gating
    # Squaring the gate to aggressively suppress names in high-volatility regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 3. Microstructure Filter: Close-to-VWAP divergence reversal
    # Increased reversal weight to -0.5 to balance momentum tail-risks and stabilize RankIC
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Liquidity Gate: 60-day Amihud-lite proxy
    # Expanded window to 60 days to align with harness liquidity filters
    amihud = (ret.abs() / (panel['value'].unstack('secid') + 1e-6)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 5. Macro Regime Gate: USDRUB 60-day trend scaling
    # Dampens signal in unstable macro environments
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 6. Signal Synthesis: Combining components additively
    # Weighting trend (0.5) against increased reversal component (-0.5)
    raw_signal = (0.5 * ZSCORE(trend) - 0.5 * ZSCORE(micro_reversion)) * vol_gate * liq_penalty * macro_mod

    # 7. Final Rank output for cross-sectional stability
    return RANK(raw_signal)