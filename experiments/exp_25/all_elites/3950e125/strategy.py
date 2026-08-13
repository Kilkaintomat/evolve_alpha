from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven pressure
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Parkinson Volatility: Use the high-low range as a proxy for intraday volatility pressure
    # This helps scale the pressure signal by current market turbulence
    parkinson_vol = (h / (l + 1e-9)).apply(np.log).rolling(10).mean()
    vol_norm_pressure = price_pressure / (parkinson_vol + 1e-9)

    # 3. Liquidity Filter: Amihud ratio (abs_ret / value) for high-quality signal selection
    amihud = (ret.abs()) / (value + 1e-9)
    liquidity_weight = 1.0 / (1.0 + amihud.rolling(20).mean())

    # 4. Macro-Conditioning: Continuous USDRUB rate of change relative to 60-day mean
    usdrub_momentum = (usdrub - usdrub.rolling(60).mean()) / (usdrub.rolling(60).std() + 1e-9)

    # 5. Signal Construction: Combine volatility-normalized pressure with liquidity-weighting
    # The signal focuses on mean-reversion filtered by high liquidity and regime trends
    raw_signal = RANK(vol_norm_pressure) * usdrub_momentum * liquidity_weight

    # 6. Persistence Enforcement: Reduced decay to 10 bars to combat stagnation
    # This forces the signal to react more rapidly to recent price events
    smoothed_alpha = DECAYLINEAR(raw_signal, 10)

    # 7. Final cross-sectional ranking
    # Ranking ensures consistent distribution and fits the long-only portfolio constraints
    return RANK(smoothed_alpha)