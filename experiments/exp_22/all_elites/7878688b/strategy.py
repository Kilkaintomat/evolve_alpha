from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data for signal processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Gap vs drift signal
    # Capture intraday mean-reversion tendencies using overnight gaps relative to price
    gap = (o / c.shift(1)) - 1.0
    
    # 2. Macro Sensitivity: Beta to exogenous shocks
    # Compute sensitivities to USDRUB and Brent as a hedge against macro-regime shifts
    ret = adj_c.pct_change(fill_method=None)
    beta_fx = REGBETA(ret, usdrub.pct_change(), 40)
    beta_oil = REGBETA(ret, brent.pct_change(), 40)
    
    # 3. Macro-Regime Factor
    # We rank the beta exposure to ensure we capture the relative sensitivity of each stock
    # Using ZSCORE for better cross-sectional differentiation than RANK alone
    macro_factor = ZSCORE(beta_fx) + ZSCORE(beta_oil)
    
    # 4. Composite Construction
    # Combine microstructure gap with macro-beta positioning
    # Multiplicative interaction between macro sensitivity and gap direction
    raw_signal = RANK(gap) * macro_factor
    
    # 5. Temporal Smoothing
    # Use a 20-bar window to reduce churn while maintaining sensitivity to new regimes
    # This addresses the high lag-1 autocorrelation (0.999) observed in parent models
    return EMA(raw_signal, 20)