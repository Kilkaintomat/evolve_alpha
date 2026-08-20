from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD, SIGN, DELTA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Trend: 120-day return smoothed to capture slow persistent alpha
    # Using 120 days reduces churn and targets structural diffusion
    trend = (c / SHIFT(c, 120)) - 1
    
    # 2. Volume Anomaly: Conviction-backed moves are more persistent
    # Normalize volume by a 120-day EMA to reduce turnover sensitivity
    vol_anomaly = v / (EMA(v, 120) + 1e-9)
    
    # 3. Macro Modulation: Brent oil trend as a proxy for MOEX macro-regime
    # Scaling the signal by the sign of the 60-day Brent change adapts to energy-sector-driven shifts
    macro_mod = SIGN(DELTA(brent, 60))
    
    # 4. Volatility Normalization: Dampen high-volatility names
    # Divide by 20-day volatility to prioritize risk-adjusted consistency
    vol_adj = 1 / (TS_STD(c / SHIFT(c, 1) - 1, 20) + 1e-9)
    
    # 5. Composite signal: Multiplicative model for feature interaction
    # Multiplicative interaction captures conviction (volume) and stability (vol-adj)
    raw = trend * vol_anomaly * vol_adj * macro_mod
    
    # 6. Final Smoothing and Z-Score Rank
    # EMA applied to the component ensures low turnover
    smoothed = EMA(raw, 60)
    return ZSCORE(smoothed)