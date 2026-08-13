from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive signals for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_lag = c.shift(1)
    
    # 1. Overnight Sentiment: Captures gap-based mean reversion
    # Split from intraday trends to isolate specific information horizons
    gap = (o - c_lag) / (c_lag + 1e-9)
    
    # 2. Intraday Momentum: Captures session-long drift
    intra = (c / o) - 1.0
    
    # 3. Volume-Weighted Trend: Persistent alpha mechanism
    # Using volume-weighted returns provides a measure of conviction
    vw_trend = EMA(ret * v, 40) / (EMA(v, 40) + 1e-9)
    
    # 4. Signal Synthesis: Combine mechanisms with distinct horizons
    # Reversal component (gap/intra) vs trend component (vw_trend)
    raw_signal = -RANK(gap) - RANK(intra) + RANK(vw_trend)
    
    # 5. Volatility Normalization: Relative regime gating
    # Scaling by relative market volatility prevents signal blow-up in high-vol regimes
    mkt_vol = mkt_ret.rolling(20).std()
    regime_gate = 1.0 - TS_RANK(mkt_vol, 252)
    
    # 6. Final signal processing
    # Apply gate and use ZSCORE to enforce cross-sectional stationarity
    final_signal = raw_signal * regime_gate
    
    return ZSCORE(final_signal)