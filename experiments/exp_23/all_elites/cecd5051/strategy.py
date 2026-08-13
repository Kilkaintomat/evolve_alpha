from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price series for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Compute price range for normalization
    rng = (h - lo).replace(0.0, np.nan)
    
    # Calculate intraday divergence: (Close vs VWAP) normalized by range
    # This captures microstructure pressure rather than simple trend following
    divergence = (c - vw) / rng
    
    # Interaction with volume to capture liquidity-validated pressure
    # Scaling by volume highlights high-conviction institutional moves
    raw_signal = divergence * v
    
    # Beta-neutralize to isolate idiosyncratic skill
    # Using 60-day window for faster adaptation to regime shifts
    beta = REGBETA(raw_signal, mkt, 60)
    resid_signal = raw_signal - beta.shift(1) * mkt
    
    # Apply decay to smooth factor path and reduce excessive churn
    # 12-day window strikes a balance between turnover and responsiveness
    smoothed_signal = DECAYLINEAR(resid_signal, 12)
    
    # Final cross-sectional ranking ensures market neutrality and robustness
    return RANK(smoothed_signal)