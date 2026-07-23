from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN, TS_STD, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack primary price, volume, and value fields to wide format
    open_px = panel["open"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")

    # 2. Scale-invariant overnight gap using LOG differences (avoids division instability on penny stocks)
    prev_close = SHIFT(adj_close, 1)
    overnight_gap = LOG(adj_close) - LOG(prev_close)
    overnight_gap_norm = ZSCORE(overnight_gap)

    # 3. Liquidity-based pressure: distance of close from VWAP normalized by 21-day volatility
    # Captures where the price closed relative to the day's execution average
    vol = TS_STD(adj_close, 21)
    vwap_pressure = (close_px - vwap) / (vol + 1e-5)
    vwap_pressure_norm = ZSCORE(vwap_pressure)

    # 4. Ruble-denominated value surge: short-term (5-day) to medium-term (63-day) relative activity
    # Highlights where material capital is actively participating
    val_surge = TS_MEAN(val, 5) / (TS_MEAN(val, 63) + 1e-5)
    val_surge_norm = ZSCORE(val_surge)

    # 5. Hybrid Signal Synthesis: combine overnight gaps with volume-weighted intraday VWAP pressure
    # This shifts the focus from pure price momentum to institutional accumulation/distribution dynamics
    liquidity_flow = overnight_gap_norm + (vwap_pressure_norm * val_surge_norm)
    combined_signal = ZSCORE(liquidity_flow)

    # 6. Apply a robust 63-day linear decay filter to minimize trading churn and T+2 implementation friction
    smoothed_signal = DECAYLINEAR(combined_signal, 63)

    # 7. Rank the final cross-section for the long-only trading book
    return RANK(smoothed_signal)