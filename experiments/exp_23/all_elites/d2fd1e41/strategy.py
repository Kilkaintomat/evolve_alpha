from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, SHIFT, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure calculations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    r = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Microstructure component: Overnight gap (log return from closing to opening)
    # This captures information flow that occurs outside of standard trading hours
    gap = (o / SHIFT(c, 1)) - 1

    # 2. Liquidity-weighted trend: Directional count modulated by relative volume
    # Use volume to confirm trend strength; divide by mean volume to avoid scale bias
    up = (c > SHIFT(c, 1)).astype(float)
    dn = (c < SHIFT(c, 1)).astype(float)
    vol_rel = v / (TS_MEAN(v, 20) + 1e-6)
    trend_strength = (TS_MEAN(up, 20) - TS_MEAN(dn, 20)) * vol_rel

    # 3. Volatility scaling to dampen signals during market instability
    # Use 20-day trailing standard deviation of returns as a regime-risk proxy
    vol_scale = TS_STD(r, 20) + 1e-6
    
    # 4. Combine signals and apply decay for recency-focused persistence
    # Integrate the gap and trend, scale by volatility to manage risk 
    combined = (gap + trend_strength) / vol_scale
    smoothed = DECAYLINEAR(combined, 20)

    # 5. Macro-regime filter
    # Only trade when currency trend is stable; this reduces noise in global risk-off regimes
    usd_trend = (usd - SHIFT(usd, 20)) / (SHIFT(usd, 20) + 1e-6)
    return smoothed * (1 + usd_trend)