from __future__ import annotations
import numpy as np
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional calculation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP divergence with relative volume weighting
    # Captured as (Close/VWAP) - 1, scaled by log relative volume to dampen outliers
    vol_med = val.rolling(20).median()
    vwap_div = ((close / (vwap + 1e-6)) - 1.0) * np.log1p(val / (vol_med + 1e-6))
    
    # 2. Residual Momentum: Isolate idiosyncratic component from market beta
    # Using 60-day beta for stability; momentum decay set to 60 to capture trends more responsively
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 3. Reversal: 20-day mean reversion to capture short-term mispricing
    # Mean reversion provides a negative correlation to momentum, diversifying the alpha
    reversal = -1.0 * ret.rolling(20).mean()

    # 4. Volatility Scaling: Standard deviation of returns to stabilize signal
    # We use 60-day window to maintain signal consistency without excessive lag
    vol_scale = TS_STD(ret, 60) + 1e-6

    # 5. Signal Construction: Blend of trend, reversal, and microstructure pressure
    # Weights adjusted to favor momentum (0.6) and reversal (0.3) with microstructure impact (0.1)
    raw_signal = (0.6 * momentum + 0.3 * reversal - 0.1 * vwap_div) / vol_scale
    
    # 6. Normalization: Final ZSCORE ensures stable ranking across the cross-section
    # This forces Gaussian distribution, capping the impact of idiosyncratic outliers
    return ZSCORE(raw_signal)