from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, EMA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Structural Trend: IMAX counts days since 30-day high to identify momentum
    trend = IMAX(h, 30) / 30.0
    
    # 2. Microstructure: Amihud-proxy to gauge liquidity-conditioned reversal
    # Using value/volume to estimate price impact; invert to favor liquid mean-reversion
    amihud = val / (v + 1e-9)
    rev = -1.0 * RANK(c.pct_change(5)) / (RANK(amihud) + 1e-9)
    
    # 3. Downside/Tail Volatility: Parkinson range as dynamic risk scaler
    # High/Low spread captures intraday shock better than standard deviation
    parkinson = (np.log(h) - np.log(l))**2
    vol_scaler = 1.0 / (EMA(parkinson, 20) + 1e-9)
    
    # 4. Composite signal generation
    # Combine trend and liquidity-aware reversal, normalized by tail risk
    raw_signal = (ZSCORE(trend) + ZSCORE(rev)) * ZSCORE(vol_scaler)
    
    # 5. Final output with longer smoothing to control turnover
    # DECAYLINEAR(25) significantly damps high-frequency noise from reversals
    return DECAYLINEAR(RANK(raw_signal), 25)