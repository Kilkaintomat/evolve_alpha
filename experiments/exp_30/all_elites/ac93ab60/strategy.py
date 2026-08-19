from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel slices for microstructure analysis
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price Pressure: Divergence of current close from the VWAP (liquidity-based reversal)
    # A negative value indicates price is below volume-weighted average, potential buy signal
    price_pressure = (c / v) - 1

    # 2. Amihud Liquidity Friction: |ret| / volume_rubles
    # Measures structural liquidity cost; higher values (illiquidity) often carry risk premia
    # Adding small constant to prevent division by zero in liquidity-starved regimes
    amihud = ret.abs() / (val + 1e6)

    # 3. Combine microstructure pressure with liquidity friction
    # We target the interaction: high illiquidity names that deviate from VWAP mean-revert strongly
    raw_alpha = - (price_pressure * amihud)

    # 4. Smoothing: Use DECAYLINEAR (60 bars) to increase signal persistence
    # This reduces turnover and ensures the signal survives the execution lag
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # 5. Final cross-sectional normalization to facilitate ranking
    # ZSCORE ensures the factor is stable across the 50-name liquid universe
    return ZSCORE(smoothed_alpha)