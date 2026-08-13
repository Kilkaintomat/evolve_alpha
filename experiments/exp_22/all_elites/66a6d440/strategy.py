from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. VWAP-Pressure Reversal
    # Divergence between price and vwap captures liquidity-driven microstructure pressure.
    vwap_spread = (c - vwap) / (c + 1e-9)
    
    # 2. Residualized Reversal
    # Residualizing returns against market beta to isolate idiosyncratic signals.
    # Using 60-day window for robust beta estimation.
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Amihud-Liquidity-Adjusted Reversal
    # Normalizing residual return by turnover helps identify tradable reversals.
    amihud = resid_ret.abs() / (val + 1e-6)
    reversal_signal = -1.0 * RANK(resid_ret / (EMA(amihud, 20) + 1e-9))
    
    # 4. Composite signal construction
    # Blending the microstructure pressure with the liquidity-adjusted reversal.
    raw_signal = reversal_signal + RANK(vwap_spread)
    
    # 5. Final signal scaling and smoothing
    # We use a shorter EMA to reduce churn while maintaining information decay.
    return SCALE(EMA(raw_signal, 10))