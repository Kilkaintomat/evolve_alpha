from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Capture Overnight vs Intraday Drift
    # Overnight gap captures informational drift; intraday captures session momentum.
    overnight = np.log((o / prev_c).replace(0, np.nan))
    intraday = np.log((c / o).replace(0, np.nan))
    
    # 2. Amihud liquidity ratio for cross-sectional conviction
    # Idiosyncratic liquidity friction helps weight momentum conviction
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    conviction = 1.0 / (amihud + 1e-9)

    # 3. Factor components: Combine drift with conviction
    # Use rank-based normalization to prevent outlier dominance
    raw_signal = (overnight + intraday) * RANK(conviction)

    # 4. Temporal Smoothing: Reduced to 40 days to improve responsiveness/decay
    smoothed_signal = EMA(raw_signal, 40)

    # 5. Beta-Neutralization
    # Remove market beta component to isolate idiosyncratic alpha
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Regime-Contingent Volatility Scaling
    # Dampen the factor intensity during high volatility regimes to stabilize performance
    vol_gate = 1.0 / (TS_STD(mkt, 20) + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Final cross-sectional rank for stable, robust portfolio construction
    return RANK(final_signal)