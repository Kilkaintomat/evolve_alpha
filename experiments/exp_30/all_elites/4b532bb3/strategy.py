from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data: prices, vwap, and volume for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')
    
    # 1. Overnight-Intraday Decomposition: capture gap-specific anomalies
    # Overnight: prev close to open; Intraday: open to close
    overnight = (o / SHIFT(c, 1)) - 1
    intraday = (c / o) - 1
    
    # 2. Volume-Price Interplay: capture institutional liquidity pressure
    # Divergence between close and vwap suggests execution flow imbalances
    # Normalize by volume to emphasize impactful trades
    pressure = (c / v - 1) * (vol / TS_MEAN(vol, 60))
    
    # 3. Combine components with sign inversion for reversal logic
    # Add dividend yield as a conditioning weight to favor stable value-reversal regimes
    raw_signal = -(overnight + intraday + pressure) * (1 + dy)
    
    # 4. Smoothing: DECAYLINEAR(90) reduces turnover while maintaining signal persistence
    # This balances responsiveness with the need to lower the turnover penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # 5. Final cross-sectional normalization for stable ranking
    return ZSCORE(smoothed_signal)