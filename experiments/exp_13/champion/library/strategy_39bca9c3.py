from __future__ import annotations

import pandas as pd
from helper import RANK, TS_MEAN, TS_STD, DELTA, TS_CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack time-series curves from the multiiindexed panel
    px = panel["adj_close"].unstack("secid")          # Split/dividend adjusted close prices
    op = panel["open"].unstack("secid")               # Raw open prices
    ret = panel["ret"].unstack("secid")                # Asset returns
    turn = panel["turnover"].unstack("secid")          # Daily asset turnovers
    
    # 1. Medium-term Volume-Price Agreement (40-day correlation)
    # Confirms trend velocity with backing turnover dynamics
    vol_price_corr = TS_CORR(ret, turn, 40)
    
    # 2. Path Quality Trend component: 80-bar volatility-adjusted trend strength
    # Uses adjusted close series to ensure split/dividend consistency
    slow_ma = TS_MEAN(px, 80)
    slow_vol = TS_STD(px, 80)
    path_quality = (px - slow_ma) / (slow_vol + 1e-8)
    
    # 3. Overnight vs Intraday Gap behavior (20-day moving average)
    # Replaces noisy 5-day price reversal with a structural liquidity timing anchor
    overnight_gap = (op - px.shift(1)) / (px.shift(1) + 1e-8)
    gap_signal = TS_MEAN(overnight_gap, 20) / (TS_STD(overnight_gap, 20) + 1e-8)
    
    # 4. Hybrid Additive Assembly
    # Avoids multiplying ranks to prevent signal destruction on negative tail values
    trend_timing = RANK(path_quality) - RANK(gap_signal)
    conditioned_signal = RANK(trend_timing) + RANK(vol_price_corr)
    
    # 5. Slow Linear Decay Filter (45 days) to severely cut turnover penalty
    # Increases the rank autocorrelation and maximizes final net Martin performance
    factor = DECAYLINEAR(RANK(conditioned_signal), 45)
    
    return factor