from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['value'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Microstructure: VWAP-to-Close deviation (Intraday pressure)
    # Normalizing by price to isolate relative magnitude of intraday mean reversion
    intraday_pressure = (vwap - c) / (c + 1e-9)

    # 2. Microstructure: Overnight gap component (Open-to-Close-prev)
    # Captures overnight sentiment shifts distinct from intraday trading pressure
    overnight_gap = (o - c_prev) / (c_prev + 1e-9)

    # 3. Liquidity: Relative Volume anomaly
    # Normalize by 60d mean to identify liquidity-driven flow anomalies
    vol_anomaly = v / (TS_MEAN(v, 60) + 1e-9)

    # 4. Signal Synthesis: Combine pressure indicators with liquidity scaling
    # Using a composite of intraday and gap components balances the microstructure signal
    raw_signal = (intraday_pressure + overnight_gap) * vol_anomaly

    # 5. Smoothing: Faster EMA (20d)
    # Aligning signal persistence with the short 2.7d IC decay horizon significantly
    # reduces the turnover regularizer penalty compared to 60d filters.
    smoothed_signal = EMA(raw_signal, 20)

    # 6. Normalization: Cross-sectional Z-score
    # Dampens outliers to ensure the ranking is based on signal distribution consistency
    # rather than extreme magnitude shocks.
    norm_signal = ZSCORE(smoothed_signal)

    # 7. Final Ranking: Stable long-only decision
    # Rank ensures cross-sectional consistency and robustness against price outliers
    return RANK(norm_signal)