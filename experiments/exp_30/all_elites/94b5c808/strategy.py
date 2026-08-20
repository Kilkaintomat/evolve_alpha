from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    c_lag = SHIFT(c, 1)
    
    # 1. Capture intraday liquidity pressure via VWAP-close divergence
    # Divergence between close and VWAP indicates potential price manipulation or liquidity exhaustion
    # We use (vwap - c) / c to normalize the divergence across assets
    divergence = (vwap - c) / (c + 1e-9)
    
    # 2. Capture overnight gap reversal
    # Over-reaction to overnight news often reverts during the day
    gap = (o - c_lag) / (c_lag + 1e-9)
    gap_reversal = -1.0 * gap
    
    # 3. Combine signals and apply strong decay-weighted smoothing (90-bar window)
    # This enforces persistence and significantly lowers signal churn (turnover)
    raw_signal = divergence + gap_reversal
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # 4. Return ZSCORE for cross-sectional ranking
    # ZSCORE ensures rank-neutrality and focuses on relative performance
    return ZSCORE(smoothed_signal)