from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized price divergence
    # Using vwap as a benchmark for execution price quality
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Trend: 60-day return momentum
    mom_60 = (c / c.shift(60)) - 1.0

    # 3. Macro-Conditioning: Sensitivity to currency shocks
    fx_tilt = CORR(ret, usdrub.diff(), 60)

    # 4. Amihud Liquidity Penalty
    # Down-weight names where return volatility is high relative to turnover (illiquidity)
    amihud = np.abs(ret) / (v + 1e-6)
    liquidity_filter = 1.0 / (1.0 + TS_MEAN(amihud, 20))

    # 5. Persistence Enforcement
    # 120-bar decay ensures signals are not over-trading current noise
    # Interaction: combine pressure/momentum with FX tilt and apply liquidity penalty
    signal_raw = (RANK(price_pressure) + RANK(mom_60)) * fx_tilt * liquidity_filter
    smoothed_alpha = DECAYLINEAR(signal_raw, 120)

    # 6. Final Ranking: Cross-sectional projection for stable book selection
    # Using rank ensures the signal remains robust to cross-sectional outliers
    return RANK(smoothed_alpha)