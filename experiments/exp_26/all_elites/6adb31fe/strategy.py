from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data for cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    c_lag = close.shift(1)

    # 1. Multi-scale Overnight Gap Signal
    # Combining short and medium horizons to balance persistence with decay
    gap = (open_px - c_lag) / (c_lag + 1e-9)
    gap_signal = 0.6 * EMA(gap, 5) + 0.4 * EMA(gap, 20)

    # 2. Liquidity-Capped Mean Reversion
    # Pressure from VWAP divergence, gated by volume to filter out illiquid noise
    pressure = (close / (vwap + 1e-9)) - 1.0
    vol_rank = RANK(volume)
    pressure_gated = pressure * vol_rank

    # 3. Microstructure friction estimation with 120d smoothing
    # Sturdy estimation prevents high-turnover signals during liquidity gaps
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ratio = (np.log(high / low))**2
    friction = EMA(ratio.rolling(2).max(), 120)

    # 4. Alpha Synthesis
    # Combine gap momentum, pressure mean-reversion, and friction volatility
    # Negative weighting on pressure to reflect reversion dynamics
    raw_signal = (2.0 * gap_signal - 1.5 * pressure_gated) * (1.0 / (1.0 + friction))

    # 5. Cross-sectional normalization
    # Final ranking for stable beta-neutral book positioning
    return RANK(raw_signal)