from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, SIGNEDPOWER, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ruonia = panel['ruonia'].unstack('secid')
    
    # 1. Residual Momentum: Isolate idiosyncratic return dynamics
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    mom = EMA(resid_ret, 20)
    
    # 2. Macro Sensitivity: Rolling correlation with RUONIA captures interest-rate cycle beta
    # This introduces a non-momentum source of alpha
    macro_beta = TS_CORR(ret, ruonia, 60)
    
    # 3. Liquidity Gating: Use Amihud proxy to dampen momentum in illiquid regimes
    # Multiplicative interaction acts as a structural gate rather than just scaling
    amihud = RANK(ret.abs() / val)
    liq_gate = 1.0 - amihud
    
    # 4. Composite signal construction
    # Combine momentum with macro sensitivity, gated by liquidity
    # ZSCORE ensures robust cross-sectional comparability
    raw_signal = (ZSCORE(mom) + ZSCORE(macro_beta)) * liq_gate
    
    # 5. Tail Sharpening: Non-linear emphasis on extreme performers
    # Reduced exponent compared to parent to prevent excessive turnover
    sharp_signal = SIGNEDPOWER(raw_signal, 1.5)
    
    # 6. Smoothing: 40-day EMA to reduce churn and align with information decay
    # A longer window ensures the signal is persistent and minimizes turnover regularizer
    return EMA(sharp_signal, 40)