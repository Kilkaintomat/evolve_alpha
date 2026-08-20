from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs to wide cross-sectional frame
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime tilt: Sign of 60-day USDRUB trend
    # Conditions momentum direction to current FX regime to reduce regime-specific risk
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_tilt = np.sign(usd_delta)

    # 2. Idiosyncratic Alpha: Beta-residualized return (126-day window)
    # Shorter window (126 vs 252) increases responsiveness to regime shifts in market neutral intent
    beta = REGBETA(ret, mkt_ret, 126)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 3. Microstructure: Normalized abnormal volume
    # Identifies institutional liquidity shocks (volume conviction)
    vol_ma = TS_MEAN(v, 60)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)

    # 4. Parkinson volatility scaling (60-day window)
    # Using a longer 60-day window to stabilize the volatility signal against spikes
    parkinson = (np.log(h / l)**2).rolling(60).mean()**0.5

    # 5. Signal integration
    # Combine idiosyncratic return, macro tilt, and abnormal volume, scaled by volatility
    raw_signal = (RANK(resid_ret) * RANK(abnormal_vol) * macro_tilt) / (parkinson + 1e-9)

    # 6. Temporal stability: Apply decay to smooth the signal
    # Increased window to 20 days reduces turnover and improves autocorr compared to the previous 5-day model
    return DECAYLINEAR(RANK(raw_signal), 20)