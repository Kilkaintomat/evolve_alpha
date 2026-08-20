from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives with alignment for cross-sectional operations
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Institutional Flow Proxy: Beta-residualized return-turnover correlation
    # Estimating beta on 250 bars to isolate idiosyncratic flow
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    # Ranking internal components for robustness against outliers
    flow = RANK(CORR(resid_ret, val, 30))
    
    # 2. Microstructure: Amihud illiquidity shock proxy
    # Captures liquidity demand per unit of volume; residualized return improves signal quality
    amihud = (resid_ret.abs() / (turnover + 1e-9)).rolling(20).mean()
    liq_shock = RANK(amihud)
    
    # 3. Dynamic Liquidity Gate
    # Use 120-day median to filter for more persistent liquidity regimes
    liq_gate = RANK(turnover.rolling(120).median())
    
    # 4. Additive Composite
    # Combines flow and liquidity shocks, scaled by a liquidity gate for conviction
    raw_signal = (flow + liq_shock) * (0.5 + 0.5 * liq_gate)
    
    # 5. Temporal Smoothing: 40-bar decay
    # Reduced window to 40 to enhance signal responsiveness and align with churn targets
    smoothed = DECAYLINEAR(raw_signal, 40)
    
    # Final ZSCORE transformation preserves magnitude differences for the beta-neutral projection
    return ZSCORE(smoothed)