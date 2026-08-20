from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary base metrics to build microstructure/momentum signals
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Price Momentum: Calculate the normalized return over 20 bars
    # Use adj_close to avoid issues with split adjustments
    ret_20 = (c / c.shift(20)) - 1.0
    
    # 2. Volatility Intensity: Use high-low range as a proxy for intraday volatility
    # This helps scale the signal so that momentum is risk-adjusted
    volatility = (h - l) / c
    
    # 3. Volume Intensity: Use turnover as a proxy for information diffusion
    # Higher volume often signals the strength of a price move
    vol_int = v / v.rolling(20).mean()
    
    # Combine into a composite score: relative strength adjusted for volatility
    # and weighted by volume intensity to favor persistent moves
    raw_signal = (ret_20 / (volatility + 1e-4)) * vol_int
    
    # 4. Smoothing: EMA reduces high frequency churn and turnover costs
    smoothed = EMA(raw_signal, 20)
    
    # 5. Robust Normalization: Use cross-sectional rank and zscore to ensure
    # the ranking is robust to varying price scales and volatility regimes
    return ZSCORE(RANK(smoothed))