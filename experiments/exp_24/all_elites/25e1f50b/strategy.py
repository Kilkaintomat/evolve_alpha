from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, RANK, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide frames
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure signal: VWAP deviation captures temporary price distortions
    # Deviation normalized by 1e-9 to prevent division by zero in illiquid names
    vwap_dev = (c - vwap) / (vwap + 1e-9)

    # 2. Volume-pressure adjustment: Normalize by 60-day relative volume to identify liquidity events
    # High relative volume indicates abnormal trading activity which often signals turning points
    rel_vol = vol / TS_MEAN(vol, 60)
    signal = vwap_dev * rel_vol

    # 3. Lottery-effect filter: penalize stocks with high MAX daily returns in the short term
    # This filter removes volatile 'lottery' stocks that typically underperform in the long run
    max_ret = TS_MAX(ret, 5)
    signal = signal - (0.5 * RANK(max_ret))

    # 4. Smoothing: EMA 60-day window reduces signal churn and noise
    # This stabilizes the ranking and keeps turnover within the 10x range target
    smoothed = EMA(signal, 60)

    # 5. Final ranking: produce cross-sectional factor for the long-only book
    return RANK(smoothed)