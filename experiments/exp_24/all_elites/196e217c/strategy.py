from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP-relative pricing pressure
    # Captured as the drift from VWAP, normalized by trading activity (turnover)
    raw_signal = (c / (vw + 1e-12) - 1) * turnover

    # 2. Smoothing: 60-day EMA to reduce churn and align with turnover penalty structure
    # This balances the need for signal responsiveness with the requirement for low turnover
    smoothed_signal = EMA(raw_signal, 60)

    # 3. Market Neutralization: Beta-residualization
    # Estimates trailing 250-day beta to strip out systematic market risk
    beta = REGBETA(ret, mkt, 250)
    
    # Return raw signal residualized against market return
    # The harness handles RankIC calculation on this residual alpha
    return smoothed_signal - (beta.shift(1) * mkt)