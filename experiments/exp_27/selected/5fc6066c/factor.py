from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price/volume data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid') # Market return for residualization
    fx_ret = panel['usdrub'].unstack('secid')   # Macro context: USDRUB
    
    # 1. Microstructure Alpha: VWAP deviation smoothed over 20 days
    # Captured as (Close/VWAP - 1). Using DECAYLINEAR to improve persistence.
    vwap_dev = DECAYLINEAR(c / vw - 1, 20)
    
    # 2. Residualization: Remove beta to market to isolate idiosyncratic momentum
    # Beta estimated on 250 bars, applied with 1-bar lag to avoid look-ahead.
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250).shift(1)
    residual_alpha = vwap_dev - beta * mkt_ret
    
    # 3. Macro Regime Filter: Condition signal on FX trend behavior
    # Interacting the microstructure alpha with the 20-day FX trend intensity.
    # This forces the signal to only activate when FX regimes align with momentum.
    fx_trend = DECAYLINEAR(fx_ret, 20)
    combined_signal = residual_alpha * fx_trend
    
    # 4. Cross-sectional Normalization: Use SCALE to maintain cross-sectional consistency
    # and ensure non-NaN output for valid liquid names.
    return SCALE(ZSCORE(combined_signal))