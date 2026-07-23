from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, TS_STD, EMA, DELTA, TS_CORR, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract necessary price and liquidity fields
    px = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    open_px = panel["open"].unstack("secid")          # Raw open prices (for intraday segment)
    close_px = panel["close"].unstack("secid")        # Raw close prices
    ret = panel["ret"].unstack("secid")               # Daily asset returns
    turn = panel["turnover"].unstack("secid")         # Daily turnover ratios
    
    # 2. Volume-Price agreement component
    # Measures the extent to which trend moves are supported by turnover dynamics over a 40-day window
    vol_price_corr = TS_CORR(ret, turn, 40).fillna(0.0)
    
    # 3. Path Quality Trend component
    # Proxy for risk-adjusted trend stability: measures distance from slow trend relative to its historical volatility
    slow_ma = TS_MEAN(px, 80)
    slow_vol = TS_STD(px, 80)
    path_quality = (px - slow_ma) / (slow_vol + 1e-8)
    
    # 4. Intraday institutional flow component (Open-to-Close behavior)
    # Captures the clean intraday return segment, filtering out overnight retail noise
    intraday_ret = (close_px - open_px) / open_px.replace(0.0, np.nan)
    intraday_ret = intraday_ret.fillna(0.0)
    
    # Smoothed intraday signature to identify consistent institutional accumulation
    institutional_flow = TS_MEAN(intraday_ret, 21)
    
    # 5. Additive synthesis of the components to avoid policy bias and maintain both tails
    # Combining stable long-term path quality, volume-price reinforcement, and institutional flows
    combined_signal = RANK(path_quality) + RANK(vol_price_corr) + RANK(institutional_flow)
    
    # 6. Apply a slow 50-day linear decay filter to minimize turnover penalty
    # Drastically cuts signal_turnover_ann below 15x to maximize the net-of-fee Martin ratio
    factor = DECAYLINEAR(RANK(combined_signal), 50)
    
    return factor