from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, LOG, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vector operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Capture Overnight vs Intraday Drift
    # Captures informational drift vs session momentum
    overnight = np.log(o / prev_c.replace(0, np.nan))
    intraday = np.log(c / o.replace(0, np.nan))
    
    # 2. Price-Volume Conviction
    # Measures participation strength to filter out low-volume noise
    conviction = CORR(ret, v, 60)
    
    # 3. Factor components
    # Blend drift with conviction to isolate high-conviction directional moves
    raw_signal = ZSCORE(overnight * conviction) + ZSCORE(intraday * conviction)

    # 4. Long-term signal smoothing (reduced to 40 for responsiveness)
    # 40-day EMA helps balance signal persistence with better responsiveness to recent regimes
    smoothed_signal = EMA(raw_signal, 40)

    # 5. Beta-Neutralization
    # Isolate idiosyncratic alpha by removing market beta sensitivity
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Stability Filtering (RSQUARE_T)
    # Rank-filter by trend stability (126-day) to focus on consistent trend regimes
    stability = RSQUARE_T(c, 126)
    final_factor = neutral_signal * RANK(stability)

    # Final cross-sectional rank for stable, robust portfolio construction.
    return RANK(final_factor)