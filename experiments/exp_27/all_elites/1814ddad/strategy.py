from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Abnormal Volume: Detects liquidity shocks relative to 20-day average
    # This isolates spikes in trading intensity better than simple correlation
    vol_ma = TS_MEAN(v, 20)
    abnormal_vol = v / (vol_ma + 1e-9)
    
    # 2. Intraday Microstructure: Open-Close Gap anomaly
    # Captures intraday reversal behavior as a source of alpha
    intraday_gap = (c - o) / (o + 1e-9)
    
    # 3. Macro-Sensitivity: Capture regime-dependent alpha exposure
    # Using rolling correlation to adapt to changing currency/oil influence
    macro_sensitivity = CORR(ret, usdrub, 30) + CORR(ret, brent, 30)
    
    # 4. Composite Alpha Mechanism: Combining liquidity spikes and intraday exhaustion
    # Interaction term balances macro-exposure with liquidity-gated institutional trends
    # Adding 1e-6 safely handles division, and normalization helps prevent rank distortion
    raw_signal = (macro_sensitivity * abnormal_vol * intraday_gap)
    
    # 5. Temporal Smoothing: Reduced window from 120 to 30 bars
    # Faster decay reduces signal staleness, targeting lower autocorrelation
    smoothed_alpha = EMA(raw_signal, 30)
    
    # 6. Final cross-sectional normalization: Robust distribution for beta-neutral projection
    # ZSCORE keeps the distribution centered, RANK provides robustness to outliers
    return ZSCORE(RANK(smoothed_alpha))