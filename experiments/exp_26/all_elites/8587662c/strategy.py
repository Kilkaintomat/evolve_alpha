from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vector operations across secid
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Capture Overnight vs Intraday Drift
    # Overnight gap captures informational drift; intraday captures session momentum.
    overnight = np.log(o / prev_c)
    intraday = np.log(c / o)
    
    # 2. Price-Volume Conviction
    # Use correlation to confirm momentum strength, avoiding low-conviction noise.
    conviction = CORR(ret, v, 60)
    
    # 3. Factor components
    # Use ZSCORE on components before blending to ensure cross-sectional balance.
    raw_signal = ZSCORE(overnight * conviction) + ZSCORE(intraday * conviction)

    # 4. Adaptive signal smoothing
    # Reduced window to 40 days to capture recent alpha and improve turnover profile.
    smoothed_signal = EMA(raw_signal, 40)

    # 5. Beta-Neutralization
    # Remove market beta component to isolate idiosyncratic alpha.
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Regime-Contingent Volatility Scaling
    # Replace inverse-volatility gate with non-linear rank-based dampening to improve robustness.
    vol_scaler = RANK(TS_STD(mkt, 20))
    # Scale factor weight: higher market vol reduces signal intensity
    final_signal = neutral_signal * (1.0 - vol_scaler)

    # Final cross-sectional rank for stable, robust portfolio construction.
    return RANK(final_signal)