from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, ZSCORE
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary inputs for liquidity pressure and macro context
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    fx = panel['usdrub'].unstack('secid') # Aggregate macro context
    
    # Calculate intraday liquidity pressure: (close - vwap) / close
    # This captures potential execution slippages and institutional imbalances
    pressure = (c - vwap) / c
    
    # Calculate normalization scaling for liquidity pressure using 60-day SMA
    # to identify abnormal price deviations relative to recent norms
    pressure_mu = SMA_CN(pressure, 60, 1)
    diff = pressure - pressure_mu
    
    # Incorporate FX macro trend: measure 120-day trend of USDRUB to condition signal
    # A positive trend in FX regimes often correlates with specific liquidity conditions on MOEX
    fx_trend = fx - SHIFT(fx, 120)
    macro_mod = np.sign(fx_trend)
    
    # Assemble the raw alpha factor using liquidity pressure conditioned by macro regime
    raw_signal = diff * macro_mod
    
    # Apply cross-sectional ZSCORE to ensure stability across days
    # then apply EMA smoothing (alpha=0.05) to reduce signal turnover.
    # EMA decay horizon is tuned to balance responsiveness with turnover reduction.
    smooth_signal = EMA(raw_signal, 20)
    
    return ZSCORE(smooth_signal)