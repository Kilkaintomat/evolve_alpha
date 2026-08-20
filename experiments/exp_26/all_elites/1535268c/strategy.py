from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_RANK, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    o = panel['open'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Overnight Sentiment: Captures gap-based mean reversion
    # Using a 1e-9 epsilon to avoid division by zero
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 2. Intraday Momentum: Captures session-long drift
    intra = (c / o) - 1.0
    
    # 3. Microstructure: Volume-weighted price trend
    # Using volume-weighted returns provides a measure of conviction
    ret = panel['ret'].unstack('secid')
    vw_trend = EMA(ret * v, 60) / (EMA(v, 60) + 1e-9)
    
    # 4. Volatility Gate: Parkinson range-based local volatility
    # Captures intraday risk dynamics better than simple return volatility
    parkinson_rs = (LOG(hi / (lo + 1e-9)))**2
    local_vol = parkinson_rs.rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (local_vol + 1e-9)
    
    # 5. Signal Synthesis with decay-based smoothing
    # DECAYLINEAR improves persistence compared to simple EMA
    raw_signal = (-RANK(gap) - RANK(intra) + RANK(vw_trend)) * vol_gate
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 6. Regime gate: Mkt volatility-based scaling
    # Prevents signal blow-up in high-vol regimes
    mkt_vol = mkt_ret.rolling(20).std()
    regime_gate = 1.0 - TS_RANK(mkt_vol, 252)
    
    final_signal = smoothed_signal * regime_gate
    
    # Final cross-sectional normalization for stable B2 projection
    return ZSCORE(final_signal)