from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SHIFT, DECAYLINEAR, TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP deviation (price pressure)
    # Captures mean-reversion potential relative to VWAP.
    price_pressure = (vwap - c) / (c + 1e-9)
    
    # 2. Liquidity weighting: Amihud-lite Illiquidity
    # Captures price-impact friction to prioritize alpha in liquid yet sensitive regime shifts.
    # Using rolling mean of daily absolute return / ruble value turnover.
    illiquidity = TS_MEAN(np.abs(ret) / (value + 1e-9), 20)
    pressure_weighted = price_pressure * RANK(illiquidity)
    
    # 3. Macro regime-gate: Smooth USDRUB volatility-adjusted trend
    # Replacing binary sign() with a tanh-based smooth transition to prevent abrupt flipping.
    macro_diff = usdrub - SHIFT(usdrub, 60)
    macro_vol = TS_STD(macro_diff, 60)
    regime_gate = np.tanh(macro_diff / (macro_vol + 1e-9)) # Using tanh for smooth regime sensitivity
    
    # 4. Signal composition
    # Combine pressure with the macro regime-gate to ensure signal conviction.
    raw_alpha = pressure_weighted * regime_gate
    
    # 5. Persistence filter: Increase decay to 30 days to match IC decay horizon
    # This reduces signal churn (improving fitness via lower turnover_reg cost).
    smoothed_alpha = DECAYLINEAR(raw_alpha, 30)
    
    # 6. Final cross-sectional ranking
    # Maintain rank structure for consistent long-only book selection.
    return RANK(smoothed_alpha)