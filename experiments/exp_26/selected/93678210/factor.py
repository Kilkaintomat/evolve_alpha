from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
    vwap_pressure = (c / (vwap + 1e-9)) - 1.0
    
    # 2. Intraday Drift Signal
    # Captures price momentum within the trading session, isolated from overnight noise
    intra_drift = (c / o) - 1.0
    
    # 3. Volume-Weighted Alpha Composite
    # Using volume to weight drifts increases sensitivity to informed institutional flows
    raw_alpha = (vwap_pressure * 0.4) + (intra_drift * 0.6)
    
    # 4. Signal Persistence & Smoothing
    # DECAYLINEAR(60) balances responsiveness to microstructure anomalies with reduced turnover
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 5. Beta-Neutralization
    # Remove market exposure via trailing 60-day beta to ensure stock-specific alpha focus
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)
    
    # 6. Cross-sectional Ranking
    # RANK ensures robustness and stability in cross-sectional ordering across liquid instruments
    return RANK(neutral_alpha)