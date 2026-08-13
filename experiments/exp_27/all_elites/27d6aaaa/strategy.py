from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives: use adjusted close for return calculations to maintain consistency
    close = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure component: price return velocity
    # Capture short-term return persistence modulated by turnover intensity to isolate frictions
    ret = close.pct_change()
    vol_norm = turnover.rolling(20).mean()
    raw_alpha = ret * vol_norm
    
    # 2. Cross-sectional lead-lag mechanism: identify predictive lead-lag relationship
    # Correlate returns with lagged market moves to identify market-sensitive microstructure reversals
    lagged_mkt = mkt_ret.shift(1)
    lead_lag = CORR(ret, lagged_mkt, 20)
    
    # 3. Combine signals: signal is inverted (negative sign) as the prior mechanism was inverted
    # Incorporate lead_lag into alpha construction, scaling by market correlation
    signal = -1.0 * (raw_alpha + lead_lag)
    
    # 4. Smoothing: use a short decay window to maintain information horizon
    # The previous 120-period window was too aggressive for short-term alpha identification
    smoothed = DECAYLINEAR(signal, 10)
    
    # 5. Final cross-sectional ranking: robust transformation for beta-neutral projection
    # RANK is safer than ZSCORE for avoiding outlier noise in the beta-neutral book
    return RANK(smoothed)