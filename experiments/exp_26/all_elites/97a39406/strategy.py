from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, EMA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price/volume data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    turnover = panel['turnover'].unstack('secid')

    # 1. Overnight vs Intraday Alpha Decomposition
    # Capture the gap as an overnight sentiment signal
    overnight_gap = (open_p / prev_close) - 1
    # Capture intraday drift to identify divergence from the gap
    intraday_drift = (close / open_p) - 1

    # 2. Abnormal Turnover for Institutional Flow
    # Normalize turnover by 20-day mean to isolate volume spikes
    avg_turnover = TS_SUM(turnover, 20) / 20
    abnormal_vol = turnover / (avg_turnover + 1e-12)

    # 3. Volatility Normalization using Cross-sectional Ranking
    # Rank-based volatility suppresses outliers more effectively than raw ranges
    # Parkinson range used as a measure of daily noise
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    parkinson = (high / (low + 1e-12)).apply(lambda x: x.apply(lambda v: (v**2) / 4 / 0.693)).rolling(20).mean()
    vol_rank = RANK(parkinson)

    # 4. Integrate components
    # Combine the gap-drift divergence with abnormal flow, penalized by volatility
    raw_signal = (overnight_gap - intraday_drift) * abnormal_vol
    factor = raw_signal / (vol_rank + 0.1)

    # 5. Stabilize via EMA for signal decay management
    # Reduce span to 5 to improve information horizon responsiveness
    smoothed = EMA(factor, span=5)

    # Final cross-sectional normalization for stability
    return ZSCORE(smoothed)