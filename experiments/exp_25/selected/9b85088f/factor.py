from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Microstructure: Price divergence relative to VWAP
    # Measures liquidity-driven pressure; normalized by price to scale across assets
    price_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Lead-Lag: Interaction with lagged market return
    # Captures predictive residuals by seeing how assets react to index shifts
    lagged_mkt = SHIFT(mkt_ret, 1)
    lead_lag_factor = price_pressure.multiply(lagged_mkt, axis=0)
    
    # 3. Liquidity Filter: Use 60-bar rolling turnover to ensure stability
    # Prevents illiquid names from introducing noise into the ranking
    liq_filter = 1.0 / (1.0 + value.rolling(60).mean())
    
    # 4. Combine signals and apply smoothing to lower turnover
    # A 45-bar decay window balances responsiveness with T+1 execution costs
    raw_signal = lead_lag_factor * liq_filter
    smoothed_alpha = DECAYLINEAR(raw_signal, 45)
    
    # 5. Volatility Normalization: Target structural risk regimes
    # 60-bar window provides robust volatility estimation
    vol_scale = TS_STD(smoothed_alpha, 60) + 1e-9
    factor_final = smoothed_alpha / vol_scale
    
    # 6. Return RANK to satisfy long-only cross-sectional book constraints
    return RANK(factor_final)