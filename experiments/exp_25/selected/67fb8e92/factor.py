from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven pressure
    # Normalized by price to keep the scale consistent across the cross-section
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Lead-lag interaction with market returns
    # Interaction with 5-day lagged market return helps capture beta-residual predictive power
    # and adapts the signal to market-wide liquidity shocks
    lagged_mkt = mkt_ret.shift(5).rolling(10).mean()
    pressure_interaction = price_pressure * lagged_mkt

    # 3. Persistence Enforcement: Increased decay to 60 bars to combat high turnover
    # Longer memory window stabilizes the signal and reduces annual turnover costs
    smoothed_alpha = DECAYLINEAR(pressure_interaction, 60)

    # 4. Final cross-sectional ranking
    # RANK ensures a robust, distribution-agnostic signal for the long-only book
    # abstaining via NaN preservation is natural here as RANK handles NaNs
    return RANK(smoothed_alpha)