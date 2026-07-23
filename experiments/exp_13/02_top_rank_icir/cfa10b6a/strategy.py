from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, TS_MEAN, TS_STD, EMA, DELTA, DECAYLINEAR, SIGN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series from the wide panel using adjusted prices
    px = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid").fillna(px)
    turnover = panel["turnover"].unstack("secid").fillna(0.0)
    div_yield = panel["div_yield"].unstack("secid").fillna(0.0)
    usdrub = panel["usdrub"].unstack("secid") # Exogenous FX context (same value across columns)
    
    # 2. Medium-term path quality trend component (80 days)
    # Normalizing distance to average by rolling volatility filters out high-noise regimes
    slow_ma = TS_MEAN(px, 80)
    slow_vol = TS_STD(px, 80)
    path_quality = (px - slow_ma) / (slow_vol + 1e-8)
    
    # 3. Continuous Volume-Weighted Price Pressure (Close vs. VWAP)
    # Captures institutional buying pressure towards the end of the trading session
    px_pressure = (px - vwap) / vwap.replace(0.0, np.nan)
    px_pressure = px_pressure.fillna(0.0)
    
    # Sign-conditioned volume flow trend over 40 days to capture persistent accumulation/distribution
    signed_flow = SIGN(px_pressure) * turnover
    stable_flow = EMA(signed_flow, 40)
    flow_trend = DELTA(stable_flow, 40)
    
    # 4. Macro-Conditioned Tilt (Beta to USDRUB changes, signed by USDRUB trend)
    # Captures how stocks react to FX fluctuations, a strong differentiator in Russia
    usdrub_ret = usdrub.pct_change(1).fillna(0.0)
    stock_ret = px.pct_change(1).fillna(0.0)
    # Estimate sensitivity to USDRUB over a robust 60-day window
    fx_beta = REGBETA(stock_ret, usdrub_ret, 60)
    # Sign by the overall USDRUB path direction to dynamically switch long/short preference
    fx_direction = SIGN(DELTA(usdrub, 60))
    macro_tilt = fx_beta * fx_direction
    
    # 5. Additive Combination using Cross-Sectional Zscores
    # Combining trend, volume flow, macro sensitivity, and dividend yield structural anchors
    z_path = ZSCORE(path_quality)
    z_flow = ZSCORE(flow_trend)
    z_macro = ZSCORE(macro_tilt)
    z_div = ZSCORE(div_yield)
    
    # Build the hybrid raw signal: rewards path quality, volume flow, macro alignment, and dividend yield
    raw_signal = z_path + z_flow + 0.5 * z_macro + 0.5 * z_div
    
    # 6. Slow final smoothing with DECAYLINEAR (60 days) to keep turnover under ~10%
    # Slowing down the ranking preserves the Martin score from transaction fee penalties
    factor = DECAYLINEAR(RANK(raw_signal), 60)
    
    return factor