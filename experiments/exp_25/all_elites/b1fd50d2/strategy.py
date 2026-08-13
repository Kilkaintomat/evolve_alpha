from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, RANK, ZSCORE, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized VWAP-based price pressure
    # Use turnover with a ZSCORE to handle outliers effectively
    t_zscore = ZSCORE(turnover)
    price_pressure = (vwap - c) / (c + 1e-9) / (t_zscore + 1e-9)

    # 2. Institutional signal: Abnormal turnover to identify liquidity shocks
    # Captures sudden changes in institutional activity/sentiment
    avg_turnover = TS_MEAN(turnover, 60)
    abnormal_turnover = turnover / (avg_turnover + 1e-9)

    # 3. Integrate signals: Combine pressure and liquidity shocks
    # Standardization ensures additive stability before ranking
    combined_signal = ZSCORE(price_pressure) * ZSCORE(abnormal_turnover)

    # 4. Smoothing: EMA(8) for better responsiveness
    # Reduces signal lag compared to previous 20-day EMA to lower IC decay
    smoothed_signal = EMA(combined_signal, 8)

    # 5. Final cross-sectional rank for stability in the long-only book
    return RANK(smoothed_signal)