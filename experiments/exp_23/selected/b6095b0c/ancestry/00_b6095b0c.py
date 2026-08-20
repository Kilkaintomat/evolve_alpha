from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data components to perform cross-sectional calculations
    # Using adj_close to avoid spurious gaps from corporate actions
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Capture overnight jump risk via adjusted price gaps
    # This signal captures mean-reversion or momentum around the overnight open
    gap = (open_p / prev_close) - 1

    # 2. Intraday pressure analysis
    # Deviation of close relative to vwap signifies institutional buying/selling pressure
    flow_pressure = (close / (vwap + 1e-9)) - 1

    # 3. Combine microstructure components
    # Combining the overnight gap and intraday pressure provides a multi-horizon view
    raw_signal = flow_pressure - gap

    # 4. Smoothing for persistence
    # 45-day window reduces churn compared to 120-day, improving signal responsiveness
    smoothed_signal = DECAYLINEAR(raw_signal, 45)

    # 5. Volatility normalization
    # Scale by 60-day return volatility to ensure consistency across market regimes
    vol_scale = TS_STD(ret, 60)
    scaled_signal = smoothed_signal / (vol_scale + 1e-9)

    # 6. Final cross-sectional ranking
    # Standardizing via RANK for the long-only book harness
    return RANK(scaled_signal)