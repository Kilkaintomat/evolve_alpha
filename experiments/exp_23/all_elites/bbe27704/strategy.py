from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    prev_close = close.shift(1)
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz Spread Proxy
    # Measures intraday bid-ask spread to capture liquidity risk premium
    spread = np.log(high / (low + 1e-6))
    # Smoothing spread over a longer window to reduce noise
    liq_spread = DECAYLINEAR(spread, 180)

    # 2. Volume-Price Interplay: VWAP-Close divergence
    # Captures intraday reversal behavior; signals under-pricing relative to volume-weighted mean
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = -ZSCORE(vwap_div)

    # 3. Overnight Gap: Capture lead-lag information from overnight price moves
    # Adding this adds an intraday dimension to the signal
    gap = np.log(open_p / (prev_close + 1e-6))
    gap_signal = ZSCORE(gap)

    # 4. Persistence Filter: Long-horizon turnover adjustment
    # Forces signal toward names with stable liquidity
    turnover_adj = DECAYLINEAR(val / (val.rolling(60).median() + 1e-6), 252)

    # 5. Composite Alpha Construction (Weighted Linear Combination)
    # Smoothed signals prevent high-churn alpha; linear combination is more robust than product
    comp = (0.4 * vwap_signal) + (0.3 * RANK(liq_spread)) + (0.3 * RANK(gap_signal))
    raw_signal = comp * RANK(turnover_adj)

    # 6. Final Ranking
    # Ranking ensures the factor is stable for the long-only book simulator
    return RANK(raw_signal)