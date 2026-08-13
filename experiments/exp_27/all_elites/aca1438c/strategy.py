from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market inputs
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: VWAP pressure signal, liquidity-weighted to ensure institutional relevance
    # High volume suggests stronger conviction behind price-vwap divergences
    pressure = (c / vw - 1) * RANK(vol)
    
    # 2. Parkinson Range-based Volatility for regime conditioning
    # Better volatility estimate for high-turnover microstructure regimes
    log_range = (np.log(hi / lo)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 20).pow(0.5) + 1e-6
    
    # 3. Trend signal: Normalized by Parkinson range to dampen momentum noise
    trend_signal = (c / c.shift(20) - 1) / vol_adj
    
    # 4. Macro-conditioning: Non-linear FX regime sensitivity
    # Capture sensitivity to USDRUB shocks using SIGNEDPOWER to isolate extreme regimes
    fx_corr = CORR(c.pct_change(), fx.pct_change(), 40)
    macro_weight = SIGNEDPOWER(ZSCORE(fx_corr), 2)
    
    # 5. Hybrid Alpha: Weighted combination prioritizing pressure over trend
    # Shift weight towards pressure to reduce turnover regularizer penalty
    raw_signal = (pressure * 0.75) + (trend_signal * 0.25)
    conditioned_signal = raw_signal * (1 + macro_weight)
    
    # 6. Smoothing: Reduced window from 40 to 25 to improve information horizon and ICIR
    smoothed = DECAYLINEAR(conditioned_signal, 25)
    
    # 7. Final ranking: Ensures cross-sectional uniform distribution for beta-neutrality
    return RANK(smoothed)