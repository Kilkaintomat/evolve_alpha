from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Using RANK to handle cross-sectional robustness
    overnight_gap = RANK(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # 60-day window for structural consistency and reduced noise
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity-Aware Microstructure Filter
    # Penalize names with high volatility relative to their average volume (Amihud-proxy)
    liq_friction = RANK(parkinson * (vol.rolling(60).mean() + 1e-9) / (vol + 1e-9))

    # 4. Macro Regime Filter: USDRUB trend conditioning
    # Moving away from beta-correlated factors toward exogenous currency stress
    fx_trend = (EMA(usdrub, 60) - EMA(usdrub, 20)) / (EMA(usdrub, 60) + 1e-9)
    regime_mask = np.tanh(fx_trend * 10.0)

    # 5. Signal Synthesis: Weighted combination
    # Blending structural trend, overnight gap, and liquidity filtering
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * liq_friction)
    
    # 6. Recursive Smoothing: DECAYLINEAR with extended windows
    # Aggressively lowering turnover by combining 360 and 540 day decay lines
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 360) + 0.5 * DECAYLINEAR(raw_signal, 540)) * regime_mask
    
    # 7. Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_signal)