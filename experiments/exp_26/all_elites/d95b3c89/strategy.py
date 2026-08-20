from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_CORR, SIGN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Use 250-day window for robust regime-stable beta
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Microstructure: Volume-Price Correlation filter
    # Using SIGN filter prevents outlier amplification while capturing conviction
    vp_corr = TS_CORR(ret, volume, 20)
    conviction_filter = SIGN(vp_corr)
    
    # 3. Parkinson volatility penalty to dampen high-volatility tail risks
    # Reduced window to 30 days to better adapt to modern regime shifts
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(30).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol + 1e-9)
    
    # 4. Composite signal: Apply filter to residual returns and dampen by vol
    raw_signal = resid_ret * conviction_filter * vol_dampener
    
    # 5. Smoothing: Increased DECAYLINEAR window to 30 to reduce turnover/penalty
    # Provides a better balance between signal persistence and information decay
    smoothed_signal = DECAYLINEAR(raw_signal, 30)
    
    # Return RANK to ensure cross-sectional stationarity for B2 projection
    return RANK(smoothed_signal)