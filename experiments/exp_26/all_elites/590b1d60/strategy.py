from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_STD, TS_SUM, ZSCORE, DELTA, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: VWAP-Close divergence, normalized by Parkinson range
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(21).mean().pow(0.5)
    vwap_pressure = -(c - vw) / (c * (parkinson_vol + 1e-9))

    # 2. Momentum: Volume-weighted return trend (60d to capture longer trends)
    vw_trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)

    # 3. Liquidity: Relative abnormal volume (60d baseline)
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. Regime Scaling: Slope of Brent crude oil trend
    # Scales signal based on macro-regime conviction
    regime_multiplier = np.sign(SLOPE_T(brent, 60))

    # 5. Alpha synthesis using RANK ensemble for distributional uniformity
    # Replaces raw ZSCORE summation to improve cross-sectional stability
    raw_alpha = (RANK(vwap_pressure) + RANK(abnormal_vol) + RANK(vw_trend)) * regime_multiplier

    # 6. Hybrid smoothing to balance responsiveness and reduce high turnover
    # 120d window chosen to improve signal persistence and lower regularizer cost
    fast_sig = DELTA(raw_alpha, 5)
    smoothed_factor = EMA(raw_alpha, 120) + 0.2 * fast_sig

    return smoothed_factor