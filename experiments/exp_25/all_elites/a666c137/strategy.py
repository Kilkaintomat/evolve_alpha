from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_close = close.shift(1)
    
    # 1. Overnight Gap signal: Capture overnight information with non-linear tail amplification
    # Use SIGNEDPOWER to emphasize significant gaps; apply moderate 20-bar decay
    gap = (open_p - prev_close) / (prev_close + 1e-9)
    gap_signal = DECAYLINEAR(SIGNEDPOWER(RANK(gap), 2.0), 20)
    
    # 2. Abnormal Volume: Normalized liquidity filter ensures signal quality
    # Median or mean-based filtering helps reduce impact of spike-related turnover noise
    abn_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
    
    # 3. Execution pressure from VWAP-close divergence
    # Use 60-day decay to enforce persistence and reduce daily turnover churn
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    pressure_signal = DECAYLINEAR(RANK(vwap_pressure), 60)
    
    # 4. Integrate components for reversal exploitation
    # Subtract pressure from gap to identify recovery potential, conditioned by relative volume
    raw_factor = (gap_signal - pressure_signal) * RANK(abn_vol)
    
    # 5. Final cross-sectional ranking provides a stable long-only signal
    # RANK ensures the output is well-distributed and suitable for the 10-stock book
    return RANK(raw_factor)