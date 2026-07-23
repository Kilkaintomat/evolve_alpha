from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, TS_MEAN, EMA, SCALE, LOG, DELTA, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant columns for cross-sectional operations
    adj_close = panel["adj_close"].unstack("secid")  # Adjusted close prices for momentum calculations
    high = panel["high"].unstack("secid")            # Raw high prices for Corwin-Schultz
    low = panel["low"].unstack("secid")             # Raw low prices for Corwin-Schultz
    volume = panel["volume"].unstack("secid")        # Trading volume for weighting

    # --- Corwin-Schultz Spread Component (Liquidity) ---
    # Based on the parent's Corwin-Schultz logic
    hl = high / low                                   # Relative daily range
    lr = np.log(hl.where(hl > 0))                     # Log daily range
    beta_cs = lr ** 2 + lr.shift(1) ** 2              # Sum of squares of two-day log ranges
    hl2 = TS_MAX(high, 2) / TS_MIN(low, 2)            # Two-day range
    gamma_cs = np.log(hl2.where(hl2 > 0)) ** 2        # Square of two-day log range
    k_cs = 3.0 - 2.0 * np.sqrt(2.0)                   # Corwin-Schultz constant
    alpha_cs = (np.sqrt(2.0 * beta_cs) - np.sqrt(beta_cs)) / k_cs - np.sqrt(gamma_cs / k_cs) # Estimated half-spread
    spread = 2.0 * (np.exp(alpha_cs) - 1.0) / (np.exp(alpha_cs) + 1.0) # Effective spread
    spread = spread.replace([np.inf, -np.inf], np.nan).clip(lower=0.0) # Clip negative spreads to zero
    # Smooth spread with a 21-day mean, and scale it for combination
    cs_factor = SCALE(TS_MEAN(spread, 21)) 

    # --- Multi-window Volume-Weighted Momentum Component ---
    # Calculate short-term (10-day) momentum
    momentum_10d = DELTA(adj_close, 10) / adj_close.shift(10)
    # Calculate average volume for the 10-day window
    avg_volume_10d = TS_MEAN(volume, 10)

    # Calculate medium-term (30-day) momentum
    momentum_30d = DELTA(adj_close, 30) / adj_close.shift(30)
    # Calculate average volume for the 30-day window
    avg_volume_30d = TS_MEAN(volume, 30)

    # Normalize average volumes to act as weights
    # Using a simple ratio to prioritize higher volume periods
    total_avg_volume = avg_volume_10d + avg_volume_30d
    weight_10d = avg_volume_10d / total_avg_volume.where(total_avg_volume != 0, np.nan)
    weight_30d = avg_volume_30d / total_avg_volume.where(total_avg_volume != 0, np.nan)

    # Combine momentum with volume weights
    # Ensure weights sum to 1 where possible, otherwise default to nan
    volume_weighted_momentum = (momentum_10d * weight_10d) + (momentum_30d * weight_30d)
    # Scale the momentum component
    momentum_factor = SCALE(volume_weighted_momentum)

    # --- Blended Factor ---
    # Combine liquidity (Corwin-Schultz) and volume-weighted momentum components
    # Giving equal weight to both components initially, can be tuned later
    blended_factor = (cs_factor * 0.5) + (momentum_factor * 0.5)

    # Final ranking across securities. Invert the rank as higher Corwin-Schultz spread (illiquidity) 
    # and higher momentum should generally be positively correlated with returns. 
    # The previous factor's negative IC suggests an inversion might be beneficial for a positive relationship.
    return RANK(blended_factor)