from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices, vwap, and turnover for microstructure analysis
    # c: close price, vw: vwap, t: turnover ratio
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')

    # Calculate microstructure leakage: VWAP pressure
    # This captures the deviation of the close from the volume-weighted average price
    # A negative deviation often signals persistent selling pressure/liquidity leakage
    vwap_pressure = (c / vw) - 1.0

    # Apply turnover smoothing via 60-bar EMA to improve signal stability
    # This reduces churn-related costs significantly compared to raw signals
    smoothed_factor = EMA(vwap_pressure * t, 60)

    # Normalize by 60-bar trailing volatility to account for structural risk regimes
    # Robustness achieved by scaling the alpha by the asset's own recent volatility
    vol_scale = TS_STD(smoothed_factor, 60) + 1e-9
    factor_vol_adj = smoothed_factor / vol_scale

    # Final cross-sectional normalization via ZSCORE to ensure ranking stability
    # This prevents extreme outliers from biasing the selection book
    return ZSCORE(factor_vol_adj)