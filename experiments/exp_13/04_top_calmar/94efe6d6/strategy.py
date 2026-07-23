from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack essential metrics
    px_close = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    vwap = panel["vwap"].unstack("secid")                    # Volume-weighted average price
    ret = panel["ret"].unstack("secid")                      # Daily returns
    turnover = panel["turnover"].unstack("secid")            # Daily turnover ratio
    val = panel["value"].unstack("secid")                    # Ruble turnover value
    
    # 1. Volume-Weighted Price Pressure (Close vs VWAP)
    # Captures intraday institutional buying pressure without relying on noisy gaps
    price_pressure = px_close / vwap.replace(0.0, np.nan) - 1.0
    
    # 2. Multi-horizon Trend Aggregation (Slower scales to minimize turnover)
    # We average 40, 80, and 160-day horizons to construct a stable structural trend footprint
    blend = None
    horizons = (40, 80, 160)
    for lag in horizons:
        price_dist = px_close / TS_MEAN(px_close, lag) - 1.0
        dist_rank = RANK(price_dist)
        blend = dist_rank if blend is None else blend + dist_rank
    trend_signal = blend / float(len(horizons))
    
    # 3. Volume-Price Validation using TS_CORR over a 40-day horizon
    # High volume accompanying upward price moves validates the macro trend direction
    vol_price_corr = TS_CORR(ret, turnover, 40)
    
    # Combine trend signals with volume-price validation securely
    validated_trend = RANK(trend_signal) + RANK(price_pressure) + RANK(vol_price_corr)
    
    # 4. Amihud Illiquidity Capture
    # Measures the price impact per ruble traded, smoothed over 63 days to stabilize
    abs_ret = ret.abs()
    amihud = TS_MEAN(abs_ret / val.replace(0.0, np.nan), 63)
    
    # 5. Cross-Sectional Interaction of Trend and Illiquidity
    # Scale neutralization prevents outlier distortion: we multiply RANKs instead of raw metrics
    # This targets high-conviction structural trends running into liquidity bottlenecks
    factor = RANK(validated_trend) * RANK(amihud)
    
    # 6. Apply slow EMA smoothing (30-day) to suppress high-frequency portfolio rebalancing
    # This directly lowers the signal turnover penalty under the T+2 execution model
    smooth_factor = EMA(RANK(factor), 30)
    
    # Final cross-sectional ranking
    return RANK(smooth_factor)