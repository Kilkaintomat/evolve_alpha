from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Volume Surge Component ---
    # Unstack the 'volume' column to get a wide DataFrame (dates x securities).
    vol = panel["volume"].unstack("secid")

    # Calculate the surge as a ratio of short-term mean volume to long-term mean volume.
    # This captures a 'volume shock' by comparing recent activity to a longer baseline.
    # Adjusted window lengths for better stability and signal quality.
    # The short window (10) remains relatively responsive, while the long window (120) provides a more stable baseline.
    surge_ratio = TS_MEAN(vol, 10) / TS_MEAN(vol, 120)

    # Apply DECAYLINEAR to the surge ratio to introduce smoothing.
    # Switching from EMA to DECAYLINEAR for a potentially more robust smoothing method,
    # aiming for a slower and smoother signal as observed in successful factors.
    # A decay window of 20 is chosen for moderate smoothing.
    smoothed_surge_ratio = DECAYLINEAR(surge_ratio, 20)

    # Cross-sectional rank the smoothed surge to normalize it.
    volume_surge_ranked = RANK(smoothed_surge_ratio)

    # --- Overnight vs Intraday Return Component ---
    # Extract 'close' and 'open' prices.
    close_prices = panel["close"].unstack("secid")
    open_prices = panel["open"].unstack("secid")

    # Calculate overnight returns (today's open / yesterday's close).
    # Using shift(1) to get yesterday's close price.
    overnight_return = open_prices / close_prices.shift(1)

    # Calculate intraday returns (today's close / today's open).
    intraday_return = close_prices / open_prices

    # Calculate the ratio of overnight to intraday returns.
    # A higher ratio suggests stronger overnight moves relative to intraday activity.
    # This explores a new mechanism for alpha generation.
    over_intra_ratio = overnight_return / intraday_return

    # Smooth the overnight/intraday ratio using DECAYLINEAR to create a more persistent signal.
    # Using a 10-bar decay window for momentum capture.
    smoothed_over_intra = DECAYLINEAR(over_intra_ratio, 10)

    # Cross-sectional rank the smoothed overnight/intraday ratio.
    over_intra_ranked = RANK(smoothed_over_intra)

    # --- Combined Factor ---
    # Combine the normalized volume surge and overnight/intraday ratio components.
    # Equal weighting is used initially to blend these two distinct alpha sources.
    # This aims to improve the factor's overall robustness and predictive power.
    combined_factor = volume_surge_ranked + over_intra_ranked

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal, aiming for improved RankIC and fitness.
    return RANK(combined_factor)