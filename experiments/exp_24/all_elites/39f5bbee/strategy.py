from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid') # Using actual turnover ratio for liquidity

    # 1. Execution pressure: Close/VWAP distance signals institutional trend following
    exec_pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Volatility: Parkinson range using High/Low to proxy daily regime volatility
    # No smoothing here to improve reactivity to sudden volatility shocks
    range_vol = ZSCORE(np.log(h / (lo + 1e-9)))

    # 3. Liquidity: Turnover normalization captures market depth dynamics
    liquidity = ZSCORE(turnover)

    # Combine microstructure signals with ZSCORE normalization for equal weighting
    # We subtract range_vol as high vol in this context often signals friction or exhaustion
    raw_signal = exec_pressure + liquidity - range_vol

    # Use a 20-day EMA for faster response than the previous 60-day window
    # This balances the turnover penalty with the need for alpha decay adjustment
    smoothed_signal = EMA(raw_signal, 20)

    # Cross-sectional rank ensures equal exposure across the 50-name liquid universe
    return RANK(smoothed_signal)