from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic inputs
    c = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    usdrub = panel["usdrub"].unstack("secid")
    ret = panel["ret"].unstack("secid")

    # 1. Microstructure signal: Liquidity-conditioned VWAP pressure
    # Captures institutional buying/selling pressure relative to the daily average
    pressure = (c - vwap) / c
    
    # 2. Macro-tilt: Sensitivity of individual stock returns to FX (USDRUB)
    # Uses 60-bar rolling correlation to identify FX-sensitive stocks
    fx_beta = TS_CORR(ret, usdrub, 60)
    
    # 3. Combine signals: Liquidity Pressure * FX Sensitivity tilt
    # Diversifies factor mechanism beyond pure price-based momentum
    combined_signal = RANK(pressure) * RANK(fx_beta)
    
    # 4. Apply smoothing to reduce churn and increase information horizon
    # Lowers signal turnover and improves stability of the factor rank
    return EMA(combined_signal, span=21)