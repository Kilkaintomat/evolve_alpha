from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, SHIFT, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking metrics for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    opn = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)

    # 1. Capture overnight vs intraday gap anomaly
    # Intraday: (close - open) / open. Overnight: (open - prev_close) / prev_close
    intraday_ret = (close / opn) - 1.0
    overnight_ret = (opn / prev_close) - 1.0
    gap_resid = intraday_ret - overnight_ret

    # 2. Beta-residualize the intraday gap signal using a stable 120-bar window
    # Window alignment (120) with smoothing window reduces noise persistence
    beta = REGBETA(gap_resid, mkt_ret, 120)
    resid_gap = gap_resid - beta.shift(1) * mkt_ret

    # 3. Microstructure pressure: close vs vwap
    # Capture intraday demand pressure, more stable than raw Amihud liquidity
    vwap_pressure = close / (vwap + 1e-12)

    # 4. Construct rank-based conviction score
    # RANK ensures cross-sectional stability and limits outlier influence
    raw_signal = RANK(resid_gap) - RANK(vwap_pressure)

    # 5. Smooth with a 180-day EMA to significantly reduce turnover
    # Higher window ensures the signal matches the survivor profile (slow, smooth, low-churn)
    smoothed_factor = EMA(raw_signal, 180)

    # Return ZSCORE to maintain scale for the harness ranker's cross-sectional analysis
    return ZSCORE(smoothed_factor)