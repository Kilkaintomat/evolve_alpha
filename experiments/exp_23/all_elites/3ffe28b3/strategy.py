from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz Spread Proxy
    # Measures intraday bid-ask spread to capture liquidity risk premium
    spread = np.log(high / low + 1e-6)
    # Smoothing spread over a longer window to reduce noise and sensitize to structural liquidity
    liq_spread = DECAYLINEAR(spread, 120)

    # 2. Volume-Price Interplay: VWAP-Close divergence
    # Captures intraday reversal behavior; signals under-pricing relative to volume-weighted mean
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = -ZSCORE(vwap_div)

    # 3. Persistence Filter: Long-horizon turnover adjustment
    # Using a 252-day decay to ensure the liquidity signal is stable and low-turnover
    # This combats the high turnover penalty seen in trend-momentum factors
    turnover_adj = DECAYLINEAR(val / val.rolling(60).median(), 252)

    # 4. Composite Alpha Construction
    # Combining liquidity risk (liq_spread) with intraday reversal (vwap_signal)
    # Suppressed by liquidity volume persistence to focus on high-conviction names
    raw_signal = vwap_signal * RANK(liq_spread) * RANK(turnover_adj)

    # 5. Final Ranking
    # Neutralize absolute scale and ensure well-behaved cross-sectional distribution
    # Ranking ensures the factor is stable for the long-only book simulator
    return RANK(raw_signal)