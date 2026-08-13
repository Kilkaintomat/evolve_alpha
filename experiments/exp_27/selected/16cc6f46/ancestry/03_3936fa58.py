from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives with alignment for cross-sectional operations
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Institutional Flow Proxy: 30-day return-turnover correlation
    # Measures institutional participation to identify accumulation or distribution.
    flow = ZSCORE(CORR(ret, val, 30))
    
    # 2. Microstructure: Amihud illiquidity shock proxy
    # Captures liquidity demand as a ratio of absolute returns to turnover.
    # High values indicate price impact per unit of volume, a robust risk-premium factor.
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(20).mean()
    liq_shock = ZSCORE(amihud)
    
    # 3. Dynamic Liquidity Gate
    # Scales signals by normalized turnover to ensure conviction is backed by volume.
    # Using ZSCORE of median turnover allows for relative comparisons across the universe.
    liq_gate = ZSCORE(turnover.rolling(60).median())
    
    # 4. Additive Composite
    # Combines flow and liquidity shocks, scaled by a liquidity gate for conviction.
    raw_signal = (flow + liq_shock) * (0.5 + 0.5 * liq_gate)
    
    # 5. Temporal Smoothing: 60-bar decay
    # Increased from 20 to 60 to align with 126-bar fitness blocks and reduce execution cost.
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # Final ZSCORE transformation preserves magnitude differences for the beta-neutral projection.
    return ZSCORE(smoothed)