from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define window lengths as configurable parameters to allow for tuning
    VOLUME_SURGE_SHORT_WINDOW = 7  # Tunable short window for volume surge, e.g., 1-2 weeks
    VOLUME_SURGE_LONG_WINDOW = 60  # Tunable long window for volume surge, e.g., 3 months
    ECHO_MOMENTUM_SHORT_SHIFT = 100  # Tunable shift for the short end of echo momentum (e.g., 4-5 months)
    ECHO_MOMENTUM_LONG_SHIFT = 200  # Tunable shift for the long end of echo momentum (e.g., 8-10 months)

    # Define weights for combining the two factors. These are now tunable parameters.
    weight_volume_surge = 0.5  # Weight for the volume surge component
    weight_echo_momentum = 0.5  # Weight for the echo momentum component

    # --- Volume Surge Factor ---
    # Calculate raw volume data per security
    vol = panel["volume"].unstack("secid")
    # Calculate a volume surge signal: ratio of short-term average volume to long-term average volume
    # Higher values indicate a recent surge in volume relative to its historical baseline
    surge = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW)
    # Rank the volume surge cross-sectionally to normalize and create a comparative signal
    rank_surge = RANK(surge)

    # --- Echo Momentum Factor ---
    # Get adjusted close prices for momentum calculation
    px = panel["adj_close"].unstack("secid")
    # Calculate 'echo' momentum: return over an intermediate past period
    # This aims to capture the momentum that is not influenced by very recent price action
    echo = px.shift(ECHO_MOMENTUM_SHORT_SHIFT) / px.shift(ECHO_MOMENTUM_LONG_SHIFT) - 1.0
    # Rank the echo momentum cross-sectionally
    rank_echo = RANK(echo)

    # --- Combined Factor ---
    # Combine the two ranked factors using tunable weights.
    # This allows for optimization of each signal's contribution to the final factor.
    combined_factor = (rank_surge * weight_volume_surge) + (rank_echo * weight_echo_momentum)

    # Return the combined factor, which is already cross-sectionally ranked by its components
    return combined_factor