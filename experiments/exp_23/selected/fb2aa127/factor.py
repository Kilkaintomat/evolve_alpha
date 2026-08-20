from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack input data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # 1. Capture overnight information gaps relative to previous close
    # Use shift(1) to avoid look-ahead, capturing directional jump risk
    gap = (o / c.shift(1)) - 1
    
    # 2. Capture intra-day institutional flow pressure via VWAP divergence
    # Price vs VWAP measures accumulated buyer/seller exhaustion
    flow_pressure = (c / vwap) - 1
    
    # 3. Multiplicative interaction to isolate aligned directional signals
    # Aligned pressure and gaps filter out mean-reversion noise
    combined_signal = gap * flow_pressure
    
    # 4. Normalize liquidity conviction using RANK-based scaling
    # Ensures uniform contribution from highly liquid vs moderately liquid names
    liq_conviction = RANK(vol) / (RANK(EMA(vol, 60)) + 1e-9)
    
    # 5. Apply adaptive decay and signal scaling
    # 30-bar decay window to reduce turnover while maintaining trend sensitivity
    weighted_signal = combined_signal * liq_conviction
    smoothed_signal = DECAYLINEAR(weighted_signal, 30)
    
    # 6. Final cross-sectional rank normalization
    # Returns the signal as a clean rank to ensure long-only book stability
    return RANK(smoothed_signal)