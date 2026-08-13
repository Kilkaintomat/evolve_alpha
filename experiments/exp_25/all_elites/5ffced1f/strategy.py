from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Microstructure: Normalized price divergence relative to VWAP
    # This pressure term captures liquidity-driven imbalances
    price_pressure = (c - vwap) / (c + 1e-9)

    # Liquidity weighting: abnormal volume proxy to dampen signal in illiquid names
    # This helps distinguish between meaningful price dislocation and noise
    liq_weight = vol / (val + 1e-9)
    weighted_pressure = price_pressure * liq_weight

    # Dual-decay signal structure:
    # 5-bar fast decay to capture immediate micro-reversals
    # 120-bar slow decay to capture persistent liquidity regime trends
    fast_alpha = DECAYLINEAR(weighted_pressure, 5)
    slow_trend = DECAYLINEAR(weighted_pressure, 120)

    # Interaction with market returns to capture residual performance
    # Market interaction adapts the strategy to regime-level liquidity shocks
    lagged_mkt = mkt_ret.shift(1).rolling(5).mean()
    combined_signal = (fast_alpha * 0.4 + slow_trend * 0.6) * lagged_mkt

    # Final ranking ensures cross-sectional robustness
    # NaN preservation is handled automatically by RANK
    return RANK(combined_signal)