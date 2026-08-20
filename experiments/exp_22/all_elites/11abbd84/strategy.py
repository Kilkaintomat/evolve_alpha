from __future__ import annotations
import pandas as pd
from helper import RANK, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # c: close price, vwap: volume weighted average price for microstructure pressure
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure pressure: VWAP relative to close captures intraday execution bias
    # Using natural log to stabilize the ratio as a factor component
    micro_pressure = (vwap / c) - 1.0
    
    # 2. Macro conditioning: Multiplier based on the 20-day trend of USDRUB
    # This forces the signal to flip polarity based on the FX regime
    macro_trend = fx - SHIFT(fx, 20)
    macro_sign = (macro_trend > 0).astype(float) * 2.0 - 1.0
    
    # 3. Combine signals and apply smoothing to reduce churn/turnover penalty
    # EMA with 10-day lookback smooths the signal without significant lag
    raw_signal = micro_pressure * macro_sign
    smoothed_signal = EMA(raw_signal, 10)
    
    # 4. Final cross-sectional RANK ensures uniform distribution across the universe
    # This maximizes the utility of the 50-stock long-only book constraint
    return RANK(smoothed_signal)