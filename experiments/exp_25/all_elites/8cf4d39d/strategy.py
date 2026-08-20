from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, SHIFT, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Price Pressure (Divergence from VWAP)
    # Normalizing by log(close) stabilizes the scale across different price regimes.
    pressure = (c - vwap) / (c.rolling(20, min_periods=10).std() + 1e-6)

    # 2. Relative Liquidity: Volume-to-Trend ratio (Relative Volume)
    # Helps isolate stocks experiencing institutional activity rather than noise.
    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-6)

    # 3. Macro-Conditioning: Trend in FX (USDRUB) as a regime-aware multiplier
    # Signals align with market-wide FX movements to capture systemic risk premiums.
    fx_trend = usdrub - SHIFT(usdrub, 20)
    fx_regime = np.sign(fx_trend)

    # 4. Composite signal generation
    # Multiplicative interaction of pressure and liquidity, gated by the FX regime.
    # Using ZSCORE ensures components scale equally before integration.
    raw_signal = ZSCORE(pressure) * ZSCORE(rel_vol) * fx_regime

    # 5. Agility Enforcement: Short 8-bar DECAYLINEAR
    # Reduces lag and increases the responsiveness to transient microstructure shifts.
    smoothed_alpha = DECAYLINEAR(raw_signal, 8)

    # Final cross-sectional ranking
    # RANK ensures stability and ensures consistent exposure across the 50-stock pool.
    return RANK(smoothed_alpha)