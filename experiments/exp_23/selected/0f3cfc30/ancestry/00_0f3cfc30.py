from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Microstructure signal: VWAP divergence captures execution pressure and intraday friction
    # A positive spread suggests price is trading above average, indicating potential overextension or momentum
    spread = (c - vwap) / (vwap + 1.0e-8)
    
    # Macro-conditioning: Sensitivity to USDRUB to capture currency-linked risk factors
    beta_fx = REGBETA(spread, usdrub.diff(), 60)
    signal = spread - beta_fx * usdrub.diff()
    
    # Market neutralization: Ensure residual performance is prioritized
    beta_mkt = REGBETA(signal, mkt_ret, 60)
    neutral_signal = signal - beta_mkt.shift(1) * mkt_ret

    # Smoothing: Use DECAYLINEAR to stabilize signal and prioritize recent information
    # Decay window of 10 provides a balance between responsiveness and turnover reduction
    smoothed_signal = DECAYLINEAR(neutral_signal, 10)

    # Ranking: The final cross-sectional signal for relative performance assessment
    return RANK(smoothed_signal)