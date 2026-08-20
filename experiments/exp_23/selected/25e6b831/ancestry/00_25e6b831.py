from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    # Use turnover to compute liquidity risk
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic Momentum: Isolate stock-specific skill using residual returns
    # We use a 60-bar window to capture intermediate-term trends while remaining responsive
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Macro-Conditioned Volatility Scaling
    # Interact signal strength with USDRUB trend to adapt to FX-linked volatility
    # This helps the factor remain relevant in regime-dependent MOEX moves
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    vol_adj = TS_STD(ret, 20)
    
    # 3. Liquidity-Risk Premium: Use turnover-adjusted idiosyncratic return
    # Focus on names that show strong residual performance relative to their liquidity churn
    # This helps avoid the 'crowded trade' bias common in high-volume names
    liq_risk = resid_ret / (turnover + 1e-6)
    
    # 4. Synthesize factors into a single adaptive alpha
    # We decay the raw signal to ensure stability and reduce turnover regularizer penalty
    signal = liq_risk * (1.0 + usdrub_trend)
    smoothed_signal = DECAYLINEAR(signal, 60)
    
    # 5. Volatility normalization and final cross-sectional rank
    # Normalizing by rolling volatility prevents high-vol names from dominating the rank
    final_signal = smoothed_signal / (vol_adj + 1e-9)
    
    return ZSCORE(final_signal)