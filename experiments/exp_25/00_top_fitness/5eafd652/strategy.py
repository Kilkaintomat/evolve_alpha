from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, SHIFT, ZSCORE, TS_STD, TS_MEAN, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: Unstacking to wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Intraday Pressure: Standardized price divergence relative to VWAP
    # Apply non-linear curvature to capture extreme microstructure events
    raw_pressure_raw = (c - vwap) / (c + 1e-9)
    intraday_pressure = SIGNEDPOWER(ZSCORE(raw_pressure_raw), 1.2)

    # 2. Overnight Gap: Captures liquidity shifts from close to open
    # ZSCORE ensures component alignment in the composite signal
    gap = ZSCORE((o / (c_prev + 1e-9)) - 1.0)
    
    # 3. Liquidity/Trend Conditioning: Correlation between returns and volume
    # Volatility-scaled volume stability filter to refine signal conviction
    vol_stability = 1.0 / (TS_STD(v, 20) / (TS_MEAN(v, 20) + 1e-9) + 1e-9)
    ret_vol_corr = TS_CORR(ret, v, 20)

    # 4. Integrated Signal Construction
    # Combined signals and apply a volume-stability filter to reduce noise
    raw_signal = (intraday_pressure + gap) * ret_vol_corr * vol_stability

    # 5. Persistence Enforcement: Use 90-day EMA to reduce churn
    # EMA with a longer window stabilizes the alpha ranking and lowers turnover penalty
    smoothed_alpha = EMA(raw_signal, 90)

    # 6. Final cross-sectional ranking
    # RANK leads to robust ordinal decisions for the long-only book
    return RANK(smoothed_alpha)