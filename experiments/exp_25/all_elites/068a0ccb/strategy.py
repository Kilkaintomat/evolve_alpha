from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for price-volume analysis
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Microstructure: Intraday Price-VWAP divergence (mean-reversion)
    # Captures institutional execution pressure relative to the daily average price
    price_pressure = (vwap - close) / (close + 1e-9)

    # 2. Microstructure: Overnight performance gap
    # Captures significant information flow occurring outside regular session hours
    gap = (open_price / prev_close) - 1.0

    # 3. Liquidity: Relative volume shock
    # Using rank-based abnormal volume to normalize across liquid/illiquid assets
    avg_vol = TS_MEAN(vol, 60)
    abn_vol = RANK(vol / (avg_vol + 1e-9))

    # 4. Composite signal creation
    # Combine microstructure factors, weighted by relative turnover intensity
    raw_signal = (ZSCORE(price_pressure) + ZSCORE(gap)) * abn_vol

    # 5. Macro-conditioning
    # Normalize alpha by USDRUB trend to account for currency-sensitive regime shifts
    macro_tilt = DELTA(usdrub, 20)
    macro_aligned = raw_signal * macro_tilt

    # 6. Temporal smoothing
    # Use 30-day DECAYLINEAR to balance signal responsiveness with turnover reduction
    # This prevents the oversmoothing observed with 90-day EMA windows
    smoothed = DECAYLINEAR(macro_aligned, 30)

    # 7. Final cross-sectional ranking
    # Ensure ordinal stability for the long-only book
    return RANK(smoothed)