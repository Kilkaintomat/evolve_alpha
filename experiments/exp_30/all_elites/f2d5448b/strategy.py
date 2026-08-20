from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Estimate Beta to isolate idiosyncratic return
    # Use 250 bars to capture stable structural beta
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # 2. Parkinson Volatility Proxy (High/Low range)
    # Captures intraday range volatility to filter out noisy lottery-style stocks
    parkinson_vol = (LOG(h / l)) ** 2
    # Smoothing volatility to ensure stable weighting
    vol_smooth = DECAYLINEAR(parkinson_vol, 60)
    
    # 3. Overnight Gap normalized by historical volatility
    # Filtering gaps by volatility ensures we only pick informative gaps
    gap = (o / c.shift(1)) - 1
    gap_signal = gap / (vol_smooth + 1e-6)
    
    # 4. Combine residual returns and gap signal, weighted by inverse volatility
    # This forces the signal to prioritize stable, lower-volatility stocks
    raw_signal = (resi_ret + gap_signal) / (vol_smooth + 1e-6)
    
    # 5. Apply decay smoothing to reduce signal churn/turnover
    # DECAYLINEAR reduces the turnover regularizer penalty by smoothing rank entries
    smooth_signal = DECAYLINEAR(raw_signal, 40)
    
    # 6. Final cross-sectional ranking
    # Returns a continuous, beta-neutral factor for the book simulator
    return RANK(smooth_signal)