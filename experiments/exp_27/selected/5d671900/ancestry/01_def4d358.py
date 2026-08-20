from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Intraday momentum: close/open - 1
    # Overnight gap: open/previous close - 1
    intraday_p = (c / o) - 1
    overnight_p = (o / prev_c) - 1

    # Price pressure relative to VWAP
    price_pressure = (c / vwap) - 1

    # Combine components with liquidity weight (volume inverse proxy)
    # Normalizing by volume helps suppress noise in low-liquidity bars
    # We use a simple aggregate to capture the price-volume interplay
    # Signal = (Intraday + Overnight + Pressure) / (1 + log(volume))
    combined = (intraday_p + overnight_p + price_pressure) / (1 + vol.apply(lambda x: x.apply(lambda y: 0 if y <= 0 else 0.1 * y)))

    # Smoothing the signal ensures persistence (low turnover)
    # A 40-bar EMA reduces noise spikes and helps survive T+1 execution lag
    smoothed = EMA(combined, 40)

    # ZSCORE standardizes the signal across the universe
    # This ensures consistency for the book projection process
    return ZSCORE(smoothed)