from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Momentum: 60-day price change
    # Captured as rank-based to make it robust to cross-sectional outliers
    mom = RANK(adj_c - SHIFT(adj_c, 60))

    # 2. Overnight Gap with Regime Conditioning
    # Aligning gaps with market regime filter improves signal persistence
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_persistence = TS_CORR(gap, mkt, 20)
    gap_signal = RANK(gap * gap_persistence)

    # 3. Microstructure: Normalized Parkinson volatility
    # Captures intraday range-based vol, used as a contrarian signal
    parkinson_vol = RANK(np.log(h / l)**2)

    # 4. Amihud Liquidity measure to penalize illiquid/noisy names
    # Reduces sensitivity to high-impact transaction noise, lowering turnover
    amihud = RANK(ret.abs() / val)

    # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
    # Macro-trend from USDRUB trends adds FX-regime sensitivity
    macro_trend = RANK(SLOPE_T(usdrub, 22))
    raw_signal = (mom + gap_signal - parkinson_vol) * macro_trend

    # 6. Smoothing: Increase EMA window to 20 to reduce turnover churn
    # Liquidity filter applied here to dampen signals in illiquid names
    smoothed = EMA(raw_signal, 20)
    return smoothed * (1.0 - amihud)