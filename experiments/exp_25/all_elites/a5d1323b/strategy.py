from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Amihud-like Liquidity Risk Proxy: abs(return) / turnover
    # Captures price impact per unit of liquidity, a robust indicator of illiquidity risk
    amihud = abs(ret) / (turnover + 1e-9)
    
    # 2. VWAP Price Pressure: Divergence of current price from volume-weighted average
    # Provides a short-term reversal signal based on execution friction
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 3. Persistence: Apply long-window decay to signals to ensure horizon alignment
    # 126 bars matches the half-year block evaluation timeframe for consistency
    alpha_signal = DECAYLINEAR(RANK(amihud), 126) + DECAYLINEAR(RANK(vwap_pressure), 126)

    # 4. Volume Filter: Rank-conditional filtering using abnormal volume
    # Only consider liquidity-confirmed signals to reduce noise contamination
    abn_vol = v / (TS_MEAN(v, 60) + 1e-9)
    vol_filter = RANK(abn_vol)
    
    # 5. Composite Alpha: Interaction between liquidity risk and filtered microstructure pressure
    # Use filter to modulate alpha strength rather than linear scaling
    raw_alpha = alpha_signal * (1.0 + 0.5 * vol_filter)

    # 6. Final cross-sectional normalization for stable ranking
    # ZSCORE used for distribution robustness across the 50-name cross-section
    return ZSCORE(raw_alpha)