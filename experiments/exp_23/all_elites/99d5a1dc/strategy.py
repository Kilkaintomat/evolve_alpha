from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_CORR, IMAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data fields for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Capture price recency using IMAX (Aroon-style signal) and normalize cross-sectionally
    # IMAX indicates how recent the high is; ranking it ensures cross-sectional robustness
    price_recency = RANK(IMAX(high, 20))

    # Capture microstructure deviation from VWAP and normalize
    # VWAP deviation often signals pressure or mean reversion opportunities
    vwap_dev = RANK((close / vwap) - 1.0)

    # Combine signals: price recency provides trend/momentum data,
    # while vwap_dev captures relative value based on volume execution
    combined_signal = price_recency - vwap_dev

    # Apply EMA to smooth the signal over time.
    # This reduces turnover and suppresses high-frequency noise that doesn't persist beyond T+1,
    # directly addressing the turnover regularizer penalty found in the parent metrics.
    return EMA(combined_signal, 5)