from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = close.pct_change()

    # 1. Microstructure component: Corwin-Schultz spread proxy
    # Captures liquidity premium; log range is a more robust volatility estimator than standard returns
    log_range = np.log(high / low).clip(lower=1e-6)**2
    micro_signal = log_range.rolling(20).mean()

    # 2. Market regime gate: 40-day return correlation to market
    # More stable than rolling signs, avoids frequent signal flips and reduces churn
    regime_gate = CORR(ret, mkt_ret, 40)

    # 3. Composite signal: interaction between microstructure and regime
    # Scales the liquidity signal by assets sensitivity to general market moves
    raw_signal = micro_signal * (1 + regime_gate)

    # 4. Smoothing: 120-day decay to match the 126-bar fitness block duration
    # High smoothing is essential to reduce the turnover penalty given the 3bp cost
    smoothed = DECAYLINEAR(raw_signal, 120)

    # 5. Cross-sectional transformation: ZSCORE to preserve relative signal strength
    # ZSCORE is often superior to RANK for beta-neutral projection stability
    return ZSCORE(smoothed)