from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure analysis
    # c: close price, v: volume, vwap: volume-weighted average price
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Microstructure pressure: Deviation of price from VWAP
    # Captures intraday mean-reversion or accumulation/exhaustion
    pressure = (c / vwap) - 1.0

    # Abnormal volume: Current volume relative to 60-day average
    # Filters out liquidity-based shocks that distort price signals
    abnormal_vol = v / TS_MEAN(v, 60)

    # Combine pressure with volume to gauge trade conviction
    # High pressure with high volume suggests trend-following exhaustion
    raw_signal = ZSCORE(pressure) * ZSCORE(abnormal_vol)

    # Apply DECAYLINEAR to smooth signal transitions and reduce turnover
    # This balances the high rank autocorrelation requirement with signal quality
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # Cross-sectional ranking for long-only book construction
    return RANK(smoothed_signal)