from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to allow cross-sectional computation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Volatility-adjusted microstructure pressure
    # Using rolling std of returns to normalize the price-to-vwap dev
    # This prevents high-volatility stocks from dominating the signal
    vol_adj = TS_STD(ret, 20) + 1e-9
    price_pressure = ((close / vwap) - 1.0) / vol_adj
    
    # 2. FX-Regime conditioning
    # Use a slow EMA trend for USDRUB to capture directional macro shifts
    fx_trend = EMA(usdrub, 60) - EMA(usdrub, 5)
    
    # 3. Macro-Micro Interaction
    # Combine the microstructure signal with FX trend influence
    raw_signal = price_pressure * fx_trend
    
    # 4. Liquidity Gate
    # Only trust signals from names with sufficient turnover
    # This filters out transient microstructure noise that increases turnover
    liquidity_mask = (turnover > 0.001).astype(float) 
    gated_signal = raw_signal * liquidity_mask
    
    # 5. Smoothing to enhance persistence
    # EMA smoothing reduces churn and aligns the signal with longer-term regimes
    smoothed = EMA(gated_signal, 20)
    
    # 6. Rank for stable cross-sectional positioning
    return RANK(ZSCORE(smoothed))