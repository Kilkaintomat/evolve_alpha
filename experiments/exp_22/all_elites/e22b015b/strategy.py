from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close and vwap from the panel
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    # Use USDRUB as a macro-regime indicator, applying a rolling mean to smooth the trend
    fx = panel['usdrub'].unstack('secid')
    fx_trend = EMA(fx.diff(1), 20)
    # Compute price-pressure: (Close - VWAP) / VWAP captures liquidity-based trading pressure
    pressure = (c - v) / v
    # Normalize pressure cross-sectionally to ensure stability and reduce noise
    pressure_rank = RANK(pressure)
    # Interact pressure with the macro regime trend to capture regime-dependent idiosyncratic performance
    # Higher pressure in an up-trending FX regime serves as a signal for residual return
    factor = pressure_rank * ZSCORE(fx_trend)
    return factor