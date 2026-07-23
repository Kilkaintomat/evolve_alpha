from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Tunable parameters for the volume surge factor
    VOLUME_SURGE_SHORT_WINDOW = 5  # Short window for volume surge mean
    VOLUME_SURGE_LONG_WINDOW = 49  # Long window for volume surge mean
    EMA_DECAY_WINDOW = 5  # Decay window for EMA smoothing of volume surge

    # Tunable parameters for the echo momentum factor
    ECHO_MOMENTUM_SHORT_SHIFT = 100  # Tunable shift for the short end of echo momentum (e.g., 4-5 months)
    ECHO_MOMENTUM_LONG_SHIFT = 200  # Tunable shift for the long end of echo momentum (e.g., 8-10 months)

    # Tunable weights for combining factors
    weight_volume_surge = 0.5  # Weight for the volume surge component
    weight_echo_momentum = 0.5  # Weight for the echo momentum component

    # --- Volume Surge Factor --- 
    # Unstack the 'volume' column to get a wide DataFrame (dates x securities).
    vol = panel["volume"].unstack("secid")
    # Calculate the surge as a ratio of short-term mean volume to long-term mean volume.
    surge_ratio = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW)
    # Apply Exponential Moving Average (EMA) to the surge ratio for smoothing.
    smoothed_surge_ratio = EMA(surge_ratio, EMA_DECAY_WINDOW)
    # Apply cross-sectional ZSCORE to standardize the smoothed surge ratio.
    zscored_surge = ZSCORE(smoothed_surge_ratio)
    # Rank the standardized surge cross-sectionally.
    rank_surge = RANK(zscored_surge)

    # --- Echo Momentum Factor (New Component) ---
    # Get adjusted close prices for momentum calculation
    px = panel["adj_close"].unstack("secid")
    # Calculate 'echo' momentum: return over an intermediate past period
    # This aims to capture the momentum that is not influenced by very recent price action
    echo_momentum = px.shift(ECHO_MOMENTUM_SHORT_SHIFT) / px.shift(ECHO_MOMENTUM_LONG_SHIFT) - 1.0
    # Rank the echo momentum cross-sectionally
    rank_echo = RANK(echo_momentum)

    # --- Combined Factor ---
    # Combine the two ranked factors using tunable weights.
    # This allows for optimization of each signal's contribution to the final factor.
    combined_factor = (rank_surge * weight_volume_surge) + (rank_echo * weight_echo_momentum)

    # Return the combined factor
    return combined_factor