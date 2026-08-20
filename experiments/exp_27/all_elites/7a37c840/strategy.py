from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Abnormal Volume: Normalize liquidity by 60-bar trend to identify shocks
    vol_ma60 = vol.rolling(60).mean()
    abnormal_vol = vol / (vol_ma60 + 1e-9)

    # 2. Volatility-Adjusted VWAP Pressure
    # Use Parkinson range to normalize pressure by intraday realized volatility
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj

    # 3. Overnight Gap: Incorporate information from non-trading hours
    overnight_gap = (open_p / close.shift(1)) - 1

    # 4. Volatility Scaling: Dampen during high volatility to manage drawdowns
    # Using rolling standard deviation of returns to scale signal intensity
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-9)

    # 5. Composite Signal: Interaction of flow shocks, pressure, and gap
    # ZSCORE components before interaction to stabilize the beta-neutral projection
    raw_signal = (ZSCORE(abnormal_vol) * ZSCORE(vwap_pressure)) + ZSCORE(overnight_gap)
    scaled_signal = raw_signal * vol_scale

    # 6. Temporal Smoothing: Apply 40-bar DECAYLINEAR to drastically reduce turnover
    # Chosen to hit the <10x turnover target for long-term stability
    smoothed = DECAYLINEAR(scaled_signal, 40)

    # 7. Final cross-sectional ranking
    # Output ranking for the beta-neutral projection engine
    return ZSCORE(RANK(smoothed))