from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized price-vwap divergence
    # Measures intraday liquidity imbalances, ranked to maintain stability
    pressure = RANK((vwap - c) / (c + 1e-9))

    # 2. Liquidity-weighted momentum
    # Captures conviction-based price trends scaled by traded volume
    vw_ret = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
    mom = RANK(vw_ret)

    # 3. Continuous regime-aware modulation
    # Use a logistic function on the market trend to provide smooth regime gating
    mkt_trend = EMA(mkt_ret, 60)
    regime_mod = 1.0 / (1.0 + np.exp(-10.0 * mkt_trend))

    # 4. Liquidity-beta proxy (Amihud interaction)
    # Identifies stocks with higher price sensitivity to market shocks
    illiquidity = RANK(ret.abs() / (val + 1e-9))

    # 5. Composite signal generation
    # Combine pressure, momentum, and liquidity signals with regime modulation
    # Rank-based components create a stable cross-sectional distribution
    raw_factor = (pressure + mom + illiquidity) * regime_mod

    # 6. Final smoothing (120-day EMA)
    # Deep smoothing reduces signal turnover to align with the <10x target
    smoothed = EMA(raw_factor, 120)

    # Return RANK to force cross-sectional stationarity for the B2 projection
    return RANK(smoothed)