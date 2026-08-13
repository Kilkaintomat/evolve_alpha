from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide format for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: (close-vwap) divergence to identify short-term mean reversion
    # This captures price deviation from volume-weighted fair value over 1d
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal volume: identify liquidity shocks relative to 60d mean
    # This weights the importance of price-pressure signal by volume conviction
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 3. Macro-regime interaction: 10d USDRUB drift
    # Used to tilt the signal during regime-compliant market environments
    macro_drift = usdrub.pct_change(10).rolling(20).mean()

    # 4. Volume-weighted return trend: 40d EMA window to capture directional momentum
    # Normalizing with volume captures informed trading directionality
    vw_ret = EMA(ret * vol, 40) / (EMA(vol, 40) + 1e-9)

    # 5. Combined alpha mechanism: blend mean-reversion (pressure) and momentum (trend)
    # We use rank normalization to handle outliers and stabilize the cross-sectional sign
    alpha = (RANK(vw_ret * abnormal_vol) * (1 + macro_drift) - RANK(pressure))

    # 6. Final smoothing (60d EMA) to reduce signal churn/turnover penalty
    # Increasing the window to 60d reduces high-frequency churn for the beta-neutral harness
    smoothed_factor = EMA(alpha, 60)

    # Return final rank-based signal normalized to [-0.5, 0.5]
    return smoothed_factor.rank(axis=1, pct=True).subtract(0.5)