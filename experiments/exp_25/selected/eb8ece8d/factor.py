from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, SHIFT, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack variables with descriptive names for clarity
    c = panel['close'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Amihud Illiquidity (Price impact proxy): absolute return / value
    # Measures cost of liquidity and microstructure friction.
    # Using rank to dampen outlier impact (Winsorization effect).
    amihud = RANK((c / c_prev - 1.0).abs() / (val + 1e-6))

    # 2. Vwap-Close Divergence: Microstructure exhaustion proxy
    # Normalized by rolling standard deviation to account for volatility clusters
    pressure = (vwap - c) / (TS_STD(c, 20) + 1e-6)

    # 3. Volatility-weighted Momentum: Relative Strength proxy
    # Captures trend quality while normalizing for regime-specific volatility
    momentum = (c / SHIFT(c, 20) - 1.0)
    vol_norm_mom = momentum / (TS_STD(c, 60) + 1e-6)

    # 4. Integrate signals: Replace macro flip with volatility-conditioned momentum
    # Inverse Amihud aligns illiquid stocks with potential mean-reverting signals
    # Pressure and volatility-normalized momentum form the idiosyncratic core
    raw_signal = RANK(-amihud) + RANK(pressure) + RANK(vol_norm_mom)

    # 5. Persistence Enforcement: 25-bar EMA
    # Increase window slightly to reduce turnover costs while maintaining responsiveness
    smoothed_alpha = EMA(raw_signal, 25)

    # Final cross-sectional ranking ensures stable long-only book selection
    return RANK(smoothed_alpha)