from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    # Use lagged close to calculate gap
    prev_close = close.shift(1)
    # Get turnover for volume-conditioning
    turnover = panel['turnover'].unstack('secid')

    # Overnight gap captures sentiment shift while market is closed
    # This is a proven source of persistent alpha
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)

    # Condition the gap signal by recent turnover (60 bars)
    # High turnover during gaps indicates stronger institutional conviction
    # Using a 60-bar window provides stability against short-term noise
    avg_turnover = turnover.rolling(60).mean()
    raw_signal = gap * avg_turnover

    # Smooth the signal with a long-term EMA to lower churn and enforce persistence
    # Reducing turnover is critical for the long-only book's performance
    smoothed = EMA(raw_signal, 60)

    # Return ZSCORE to provide cross-sectional ranking
    # ZSCORE is robust to extreme outliers compared to raw rank thresholds
    return ZSCORE(smoothed)