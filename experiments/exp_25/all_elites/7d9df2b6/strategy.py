from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['value'].unstack('secid')

    # Mechanism 1: Microstructure price pressure (proximity to VWAP)
    # Close relative to VWAP captures intra-day slippage and order imbalance effects.
    pressure = (close / (vwap + 1e-9)) - 1

    # Mechanism 2: Amihud illiquidity (abs return / turnover value)
    # Measures cost of liquidity provision; typically inversely related to future alpha.
    # Rolling mean smoothing prevents noise spikes in the liquidity metric.
    illiquidity = TS_MEAN(ret.abs() / (vol + 1e-9), 20)

    # Combine signals: Pressure + negative Illiquidity (higher liquidity = better)
    # Using RANK allows combining disparate scales into a unified cross-sectional signal.
    raw_signal = RANK(pressure) - RANK(illiquidity)

    # Final cross-sectional normalization to ensure consistent ranking range.
    return ZSCORE(raw_signal)