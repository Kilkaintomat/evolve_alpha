from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Abnormal Volume: Detects liquidity shocks relative to 20d mean
    v_ma = v.rolling(20).mean()
    abnormal_vol = v / (v_ma + 1e-9)

    # 2. Overnight vs Intraday Gap: Captures microstructure risk
    daily_range = (h - l).replace(0, 1e-9)
    overnight_gap = (o / prev_c - 1) / daily_range

    # 3. Spread Proxy: Normalized high-low volatility
    spread = (h / l) - 1

    # 4. Composite Signal: Interaction of liquidity shocks and gap behavior
    # The interaction isolates anomalies in liquidity-heavy regimes
    raw_signal = (overnight_gap * abnormal_vol) / (spread.rolling(20).mean() + 1e-6)

    # 5. Temporal Smoothing: Reduced window (30-bar) to capture fresher signals
    # This addresses the 0.997 autocorrelation issue of the parent
    smoothed_alpha = EMA(raw_signal, 30)

    # 6. Final cross-sectional normalization: Ensure robust distribution
    # ZSCORE/RANK maintains standard distribution for neutral projection
    return ZSCORE(RANK(smoothed_alpha))