from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, EMA, ZSCORE, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Dual-window momentum differential for trend acceleration
    # Isolates price momentum shifts better than a single static window
    mom_diff = EMA(adj_c, 20) - EMA(adj_c, 120)

    # 2. Overnight sentiment: Capture gap component independent of intraday trends
    gap = (o / SHIFT(c, 1)) - 1.0

    # 3. Microstructure-aware signal: range-to-volume exhaustion
    # ZSCORE preserves magnitude differences to identify extreme liquidity regimes
    micro_reversal = ZSCORE((h - l) / (v + 1e-6))

    # 4. Composite Alpha: Combine trend acceleration, overnight gaps, and mean-reversion
    # We subtract microstructure and gap signals to play reversal and drift-based anomalies
    raw_signal = RANK(mom_diff) - RANK(micro_reversal) - RANK(gap)

    # 5. Volatility Normalization: Capture regime-based risk scaling
    # Using 120-day STD to stabilize signal cross-sectionally
    vol = TS_STD(adj_c.pct_change(1), 120)

    # Return final risk-adjusted factor
    return raw_signal / (vol + 1e-9)