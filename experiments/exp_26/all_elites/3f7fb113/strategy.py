from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market inputs
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    # Use USDRUB as a macro-regime proxy for MOEX risk factors
    fx = panel['usdrub'].unstack('secid')
    # Calculate return and daily vol for scaling
    ret = c.pct_change()
    vol = TS_STD(ret, 20)
    # 1. Structural Momentum: 60-day return captures trend
    trend = (c / SHIFT(c, 60)) - 1
    # 2. Microstructure Gap: normalised by vol to ensure cross-sectional comparability
    gap = ((o / SHIFT(c, 1)) - 1) / (vol + 1e-6)
    # 3. Macro-Conditioning: Interaction with FX trend to capture external risk sensitivity
    fx_trend = (fx / SHIFT(fx, 20)) - 1
    # Composite alpha signal
    raw_alpha = (trend + gap) * (1.0 + fx_trend)
    # 4. Adaptive Smoothing: EMA with shorter span (20) to address excessive persistence
    # EMA prioritize recent data, improving martin_recency
    smoothed = EMA(raw_alpha, span=20)
    # 5. Cross-sectional rank output for beta-neutral book construction
    return smoothed.rank(axis=1, pct=True) - 0.5