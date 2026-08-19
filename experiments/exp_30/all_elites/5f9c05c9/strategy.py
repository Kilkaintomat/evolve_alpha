from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and turnover data to construct liquidity-sensitive signals
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    turnover = panel['turnover'].unstack('secid')

    # Calculate overnight gap: (open - prev_close) / prev_close
    # This captures the sentiment shift during the closed-market hours
    gap = (open_p - close_lag) / close_lag.replace(0, 1e-6)

    # Interaction: Overnight gap * rolling average turnover
    # High turnover during the gap signal indicates stronger institutional conviction
    # and higher predictability of the following intraday price drift
    raw_signal = gap * turnover.rolling(20).mean()

    # Smooth the signal with a 60-bar EMA to reduce noise and lower churn
    # High-turnover signals fail due to commission, so we enforce persistence
    smoothed_signal = EMA(raw_signal, 60)

    # Normalize via ZSCORE to generate a cross-sectional ranking
    # Ensures the factor is rank-neutral and focuses on relative performance
    return ZSCORE(smoothed_signal)