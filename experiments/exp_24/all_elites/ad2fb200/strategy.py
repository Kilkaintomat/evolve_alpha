from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, SIGN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    v = panel['value'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Amihud-style liquidity friction
    # Measures ratio of return to ruble turnover; captures price impact of liquidity shocks
    amihud = r.abs() / (v + 1e-9)
    
    # 2. Macro conditioning: USDRUB trend signal
    # Captures regime sensitivity to FX, which is a major factor in MOEX
    usd_trend = (usd - usd.shift(20)) / (usd.shift(20) + 1e-9)
    
    # 3. Combine: Signal = Amihud friction * FX direction
    # This creates a macro-conditioned liquidity factor
    raw_signal = RANK(amihud) * SIGN(usd_trend)

    # 4. Smoothing: EMA/DecayLinear to balance reactivity and persistence
    # 20-day decay reduces high-frequency noise and lowers turnover regularizer
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # 5. Final output: Rank ensures the cross-sectional ordering required for long-only books
    # We return the cross-sectional ranking of the combined signal
    return RANK(smoothed_signal)