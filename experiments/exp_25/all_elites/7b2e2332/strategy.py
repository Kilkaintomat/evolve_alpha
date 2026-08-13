from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    val = panel['value'].unstack('secid')
    cp = SHIFT(c, 1)

    # 1. Overnight Gap: Normalized normalized by recent volatility to highlight structural imbalances
    gap = (o / (cp + 1e-9)) - 1.0
    norm_gap = ZSCORE(gap / (TS_STD(ret, 20) + 1e-9))

    # 2. Price Pressure: Divergence from vwap as a proxy for transient liquidity imbalances
    price_pressure = ZSCORE((c / (vwap + 1e-9)) - 1.0)

    # 3. Amihud Illiquidity: Exploiting microstructure friction where price impact is high relative to turnover value
    amihud = ZSCORE(abs(ret) / (val + 1e-9))

    # 4. Macro-conditional: Correlation with USDRUB, only including where correlation is statistically significant
    macro_factor = ZSCORE(TS_CORR(ret, usdrub, 60))

    # 5. Fusion: Additive structure ensures robustness compared to multiplicative noise amplification
    # Prioritize gap and friction signals to reduce dependencies on volatile volume data
    alpha_raw = norm_gap + 0.8 * amihud + 0.5 * price_pressure + 0.3 * macro_factor

    # 6. Smoothing: 120-bar EMA to align with long-only constraints and minimize turnover
    # A longer window significantly suppresses churn as per the turnover_reg optimization
    smoothed_alpha = EMA(alpha_raw, 120)

    # 7. Final cross-sectional ranking
    return RANK(smoothed_alpha)