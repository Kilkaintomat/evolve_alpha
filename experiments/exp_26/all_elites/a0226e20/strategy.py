from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive signals for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Overnight Gap: Capture mean reversion from overnight sentiment
    gap = (open_p - close_lag) / (close_lag + 1e-9)
    
    # 2. Intraday Momentum: Capture session-long drift (close/open - 1)
    intra = (close / open_p) - 1.0
    
    # 3. Volume-Weighted Trend: Measure institutional conviction
    # Using volume-weighted returns stabilizes the momentum signal against low-volume noise
    vw_trend = EMA(ret * vol, 40) / (EMA(vol, 40) + 1e-9)
    
    # 4. Signal Synthesis: Combine mechanisms with distinct horizons
    # Reversal component (gap/intra) vs trend component (vw_trend)
    # Signs chosen based on standard mean reversion/momentum anomalies
    raw_signal = -RANK(gap) - RANK(intra) + RANK(vw_trend)
    
    # 5. Volatility Normalization: Regime gating based on market volatility
    # Scaling by relative market volatility prevents signal blow-up in high-vol regimes
    mkt_vol = mkt_ret.rolling(20).std()
    regime_gate = 1.0 - TS_RANK(mkt_vol, 252)
    
    # 6. Final signal processing with cross-sectional Z-score normalization
    # ZSCORE ensures stable cross-sectional ordering and prevents outlier dominance
    final_signal = raw_signal * regime_gate
    
    return ZSCORE(final_signal)