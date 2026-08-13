from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vector operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Capture Overnight vs Intraday Drift
    # Overnight gap captures informational drift; intraday captures session momentum.
    overnight = np.log(o / prev_c)
    intraday = np.log(c / o)
    
    # 2. Price-Volume Conviction
    # Identify trends with high participation to avoid flagging low-volume noise.
    conviction = CORR(ret, v, 60)
    
    # 3. Factor components
    # Use ZSCORE on components before blending to ensure cross-sectional balance.
    comp_a = ZSCORE(overnight * conviction)
    comp_b = ZSCORE(intraday * conviction)
    raw_signal = comp_a + comp_b

    # 4. Long-term signal smoothing
    # Using 252-day EMA to align with lower turnover requirements and structural persistence.
    smoothed_signal = EMA(raw_signal, 252)

    # 5. Beta-Neutralization
    # Remove market beta component to isolate idiosyncratic alpha.
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Regime-Contingent Volatility Scaling
    # Dampen the factor intensity during high volatility regimes to improve Martin Recency.
    vol_gate = 1.0 / (TS_STD(mkt, 20) + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Final cross-sectional rank for stable, robust portfolio construction.
    return RANK(final_signal)