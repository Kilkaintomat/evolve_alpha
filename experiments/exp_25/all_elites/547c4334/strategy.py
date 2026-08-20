from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, TS_MEAN, TS_STD, SHIFT, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for per-security processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # 1. Macro-context: USDRUB trend as a regime multiplier
    # Measures the 60-day relative strength of FX to scale factor exposure
    usdrub_ma = EMA(usdrub, 60)
    regime_tilt = np.sign(usdrub / usdrub_ma - 1.0)

    # 2. Structural Lead-Lag: Beta to lagged market moves
    # Captures cross-sectional lead-lag effects instead of raw momentum
    beta_lead = CORR(ret, SHIFT(mkt, 1), 60)
    
    # 3. Overnight Information Asymmetry: 5-day smoothed gap trend
    # Smoothed to isolate reliable overnight sentiment from daily noise
    gap = (open_p / SHIFT(close, 1)) - 1.0
    gap_trend = EMA(gap, 5)
    
    # 4. Liquidity-weighted signal construction
    # Use relative volume to ensure signal strength is backed by sufficient liquidity
    rel_vol = vol / TS_MEAN(vol, 60)
    
    # 5. Composite Signal Integration
    # Multiplicative interaction between regime, lead-lag, and gap signals
    raw_signal = (beta_lead * regime_tilt + ZSCORE(gap_trend)) * rel_vol
    
    # 6. Apply 40-bar EMA to force lower churn and higher autocorrelation
    # Target autocorrelation > 0.9 to reduce signal_turnover_ann costs
    smoothed_signal = EMA(raw_signal, 40)
    
    # Final cross-sectional ranking
    # Return the ranked signal for long-only Alpha book
    return RANK(smoothed_signal)