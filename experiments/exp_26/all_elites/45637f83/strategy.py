from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for persistent, volume-weighted conviction
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_norm, 252)

    # 2. Volatility Dampener: Parkinson range to capture intraday noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 3. Microstructure Filter: Close-to-VWAP divergence with liquidity-aware scaling
    # Using EMA on turnover to dampen noise-induced reversion signals
    turnover_ratio = turnover / (EMA(turnover, 60) + 1e-9)
    micro_reversion = ((close / vwap) - 1.0) * turnover_ratio

    # 4. Macro-Regime Dampener: USDRUB volatility filter
    # High FX volatility often correlates with broader market stress
    ru_vol = EMA(usdrub.diff().abs(), 60)
    regime_dampener = 1.0 / (1.0 + ru_vol)

    # 5. Signal Synthesis: Combine trend and microstructure with regime filters
    # Multiplicative structure ensures the signal is naturally dampened in high-volatility regimes
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion)) * vol_gate * regime_dampener

    # 6. Final cross-sectional rank for beta-neutral execution
    return RANK(raw_signal)