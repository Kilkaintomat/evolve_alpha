from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core fields to wide format for cross-sectional operations
    # adj_close for returns, volume for liquidity conviction
    ac = panel["adj_close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # Define lookback windows: 50 bars for stability, 10 for tactical momentum
    window_slow = 50
    window_fast = 10
    
    # 1. Idiosyncratic Residualization
    # Isolate stock-specific returns by removing market beta component
    # We use a 50-bar rolling regression to capture local beta stability
    idio_ret = REGRESI(ret, mkt_ret, window_slow)
    
    # 2. Continuous Tactical Momentum
    # Instead of binary up/down, use TS_RANK to capture relative return strength
    # A 10-bar window (1 trading day) focuses on short-term alpha persistence
    mom_signal = TS_RANK(idio_ret, window_fast)
    
    # 3. Relative Volume Conviction
    # Scale returns by abnormal volume participation relative to stock's own history
    # RANK ensures the volume multiplier is comparable across names of different sizes
    rel_vol = RANK(v / TS_MEAN(v, window_slow))
    
    # 4. Volatility Normalization
    # Penalize high-volatility names to improve the risk-adjusted contribution (Sharpe)
    # We use a ZSCORE of the std to ensure we aren't just picking low-vol stocks
    vol_penalty = ZSCORE(TS_STD(idio_ret, window_slow))
    
    # 5. Signal Synthesis
    # Combine momentum and volume conviction, then adjust for idiosyncratic volatility
    # This creates a conviction-weighted residual momentum factor
    raw_conviction = mom_signal * rel_vol
    adj_signal = raw_conviction - 0.2 * vol_penalty
    
    # 6. Smoothing and Final Ranking
    # DECAYLINEAR(20) reduces signal churn (turnover) while maintaining responsiveness
    # RANK(EMA(...)) ensures the factor is robust to cross-sectional outliers for B2
    smoothed_signal = DECAYLINEAR(adj_signal, 20)
    final_factor = RANK(EMA(smoothed_signal, 10))
    
    return final_factor