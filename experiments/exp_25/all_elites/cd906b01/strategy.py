from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, SLOPE_T, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and macro context for the signal construction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Capture momentum via a shorter-window trend on the 12-bar moving average
    # Using a 12-bar slope provides a balance between persistence and sensitivity
    trend = SLOPE_T(TS_MEAN(c, 12), 12)
    
    # 2. Add microstructure pressure: (Close - VWAP) / Close
    # This captures short-term liquidity imbalances and intraday friction
    pressure = (c - vwap) / (c + 1e-9)
    
    # 3. Macro-conditioning: Interaction with USDRUB FX momentum
    # We use 5-day delta of USDRUB to capture short-term currency regime shifts
    fx_momentum = (usdrub - SHIFT(usdrub, 5)) / (SHIFT(usdrub, 5) + 1e-9)
    
    # Construct a composite signal: Trend-following modulated by microstructure and FX regime
    # Scaling pressure by FX momentum allows the factor to react to currency-influenced market stress
    combined = trend + ZSCORE(pressure) * (1 + fx_momentum)
    
    # 4. Volatility-adjusted scaling to manage drawdowns
    # Penalizing high-volatility assets helps optimize the risk-adjusted return (Martin ratio)
    vol_adj = combined / (TS_STD(combined, 20) + 1e-9)
    
    # Final cross-sectional ranking to ensure uniform distribution and turnover control
    return RANK(vol_adj)