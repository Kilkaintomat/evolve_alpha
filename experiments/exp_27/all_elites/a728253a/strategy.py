from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MEAN
from seed_pools.ops import LESS

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw price data for vector operations
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")

    # Calculate lower shadow relative to daily range
    # Using a small epsilon to avoid division by zero
    range_val = h - lo + 1e-12
    raw_signal = (LESS(o, c) - lo) / range_val

    # Normalize by 20-day rolling volatility proxy (parkinson-style volatility approximation)
    # This stabilizes the signal during high-volatility regimes
    vol_norm = EMA(range_val, 20)
    scaled_signal = raw_signal / (vol_norm + 1e-12)

    # Incorporate volume intensity to filter out low-conviction days
    # This captures institutional flow rather than just intraday wick noise
    vol_weight = v / EMA(v, 20)
    weighted_signal = scaled_signal * vol_weight

    # Apply EMA smoothing to the signal to reduce daily turnover
    # and improve information persistence (decay horizon optimization)
    return EMA(weighted_signal, 20)