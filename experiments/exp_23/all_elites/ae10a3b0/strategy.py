from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MEAN, RSQUARE_T, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for cross-sectional processing
    # Using adj_close for momentum and raw open/close for gap analysis
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Momentum: 22-day trend intensity
    mom = (c / c.shift(22)) - 1.0
    # Penalize momentum with low trend R^2 to focus on consistent moves
    trend_r2 = RSQUARE_T(c, 22)
    mom_quality = mom * trend_r2

    # 2. Reversal: 3-day return flip
    # Short-term liquidity-providing anomaly
    rev = -((c / c.shift(3)) - 1.0)

    # 3. Overnight Gap: (Open - Prev Close) / Prev Close
    # Captures overnight news/risk which is distinct from intraday momentum
    gap = (o / c.shift(1)) - 1.0

    # 4. Volatility Scaling: Parkinson Range
    # Normalized by dispersion to avoid high-risk regimes
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    vol_scale = parkinson + 1e-6

    # 5. Component Standardization
    # ZSCORE ensures signals contribute equally despite scale differences
    z_mom = ZSCORE(mom_quality)
    z_rev = ZSCORE(rev)
    z_gap = ZSCORE(gap)

    # 6. Combined Alpha Construction
    # Incorporate macro-beta loading using FX trend to identify regime sensitivity
    fx_trend = (fx / fx.shift(20)) - 1.0
    raw_alpha = (z_mom + z_rev + z_gap) * fx_trend

    # 7. Smoothing and Normalization
    # Reduced EMA window to 5 to prioritize reactivity and reduce rank autocorrelation
    smoothed = EMA(raw_alpha / vol_scale, 5)

    # 8. Final output ranked cross-sectionally for book stability
    return RANK(smoothed)