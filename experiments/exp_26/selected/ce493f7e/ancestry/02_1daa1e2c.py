from __future__ import annotations
import pandas as pd
from helper import SCALE, TS_SUM, SHIFT, TS_CORR, ZSCORE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    
    # 1. Price mean-reversion component
    # Captured as the divergence from 7-day moving average
    mr_raw = TS_SUM(c, 7) / 7.0 - c
    mr_signal = ZSCORE(mr_raw)
    
    # 2. VWAP-Price microstructure trend
    # Correlation of VWAP to lagged Close captures persistent liquidity flow
    # Using ZSCORE to normalize magnitude relative to MR_signal
    corr_raw = TS_CORR(vw, SHIFT(c, 5), 180)
    corr_signal = ZSCORE(corr_raw)
    
    # 3. Macro-regime conditioning
    # Determine sign of macro-trend to flip or scale factor exposure
    usd_trend = usd - SHIFT(usd, 20)
    regime = (usd_trend > 0).astype(float) * 2.0 - 1.0
    
    # 4. Multi-Stage smoothing to reduce signal churn
    # DECAYLINEAR focuses on recent data, while EMA ensures persistence
    combined = mr_signal + corr_signal
    smoothed = EMA(DECAYLINEAR(combined, 30), 20)
    
    # 5. Final Normalization and regime application
    # Final output is rank-stable and conditioned on FX regime
    return ZSCORE(smoothed * regime)