from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_MEAN, SIGNEDPOWER, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Price-Volume Interplay: Trend linearity vs volume-based liquidity
    # RSQUARE_T captures price conviction, while relative volume (Amihud proxy) filters liquidity
    linearity = RSQUARE_T(c, 30)
    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
    vol_weight = RANK(turnover_ratio)

    # 2. Advanced Volatility Normalization: Parkinson range instead of simple return std
    # Parkinson range is more stable to microstructure noise than daily return standard deviation
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 20)

    # 3. Dynamic Refresh: 21-day reversal to reduce turnover compared to 5-day version
    # Using SIGNEDPOWER allows the reversal to interact non-linearly with the trend
    rev = RANK(r.rolling(21).sum())
    nonlinear_rev = SIGNEDPOWER(rev, 1.5)

    # 4. Composite Signal Construction: Trend-following with non-linear reversal interaction
    # Combining linearity and reversal through a non-linear gate to filter out noisy signals
    # Normalized by Parkinson vol to scale down signal in high-volatility, low-liquidity regimes
    raw_signal = (linearity * vol_weight - 0.5 * nonlinear_rev) / (vol_norm + 1e-9)

    # 5. Final Cross-Sectional Ranking
    # Using ZSCORE before RANK helps dampen extreme outliers in the cross-section
    return RANK(ZSCORE(raw_signal))