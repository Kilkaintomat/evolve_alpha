from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_STD, EMA, DELTA, TS_CORR, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack the daily bar metrics from the panel
    px = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    ret = panel["ret"].unstack("secid")                # Daily asset returns
    turn = panel["turnover"].unstack("secid")          # Daily turnover ratios
    
    # 1. Volume-Price agreement component (Medium term: 40-day correlation)
    # Validates whether the price changes are highly supported by daily turnover dynamics
    vol_price_corr = TS_CORR(ret, turn, 40)
    
    # 2. Path Quality Trend component: Trend stability via rolling Standard Deviation
    # We measure the ratio of a slow trend (80 days) relative to its volatility (80 days)
    # This gives a proxy of Sharpe-like path quality rather than a pure distance-to-average price
    slow_ma = TS_MEAN(px, 80)
    slow_vol = TS_STD(px, 80)
    path_quality = (px - slow_ma) / (slow_vol + 1e-8)
    
    # 3. Short-term Reversal Anchor (5-day overextension delta)
    # Subtracting the short-term reversal helps time the entry into the primary trend
    reversal_anchor = DELTA(px, 5) / (TS_STD(px, 5) + 1e-8)
    
    # Combine trend path quality with the reversal anchor to improve entry timing
    trend_signal = RANK(path_quality) - RANK(reversal_anchor)
    
    # 4. Integrate Volume-price correlation conditioning
    # High positive volume-price association confirms the direction and sustainability of the trend
    conditioned_signal = RANK(trend_signal) * RANK(vol_price_corr)
    
    # 5. Apply linear decay smoothing over 25 days to keep turnover low and stable
    # DECAYLINEAR effectively manages the trade-off between signal decay and execution fee drag
    factor = DECAYLINEAR(RANK(conditioned_signal), 25)
    
    return factor