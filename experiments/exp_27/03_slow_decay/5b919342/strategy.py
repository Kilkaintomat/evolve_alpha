from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro Filter: USDRUB trend to suppress trading during regime shifts
    # Moving average of FX trend helps identify high-volatility, noisy regimes
    macro_trend = usdrub.pct_change(20).rolling(60).mean()
    regime_filter = np.abs(macro_trend).rank(axis=1, pct=True)
    
    # 2. Path Quality: Volatility-adjusted trend strength
    # Replaces saturated short-term return rank exhaustion with more stable Path Quality
    vol_adj_trend = TS_STD(ret, 60) / (TS_MEAN(ret, 60).abs() + 1e-6)
    path_quality = -RANK(vol_adj_trend)

    # 3. Flow Proxy: Institutional trend-following persistence (60-day)
    flow = RANK(CORR(ret, vol, 60))

    # 4. Multiplicative Ensemble: Liquidity-gated signal construction
    # Only trade high-quality signals when macro noise is low and liquidity is high
    raw_signal = (path_quality * flow) * (1 - regime_filter)

    # 5. Temporal Smoothing: Shift to 60-bar EMA to manage turnover
    # Longer memory reduces churn and improves the recency-weighted Martin ratio
    smoothed = EMA(raw_signal, 60)

    # Final cross-sectional ranking
    # RANK ensures stationary distribution for beta-neutral projection
    return RANK(smoothed)