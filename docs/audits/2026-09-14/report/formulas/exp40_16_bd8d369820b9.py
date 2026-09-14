from __future__ import annotations

import pandas as pd

from helper import SHIFT, RANK, ZSCORE
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract features from panel
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")

    # Calculate mid-price momentum with a shorter lag (5 bars) for faster response
    mid_price = (h + l) / 2
    price_diff = mid_price - (SHIFT(h, 5) + SHIFT(l, 5)) / 2

    # Normalize the volatility-volume proxy using RANK to improve RankIC stability
    # Added small epsilon to denominator to prevent division by zero in low-volume bars
    vol_spread = RANK((h - l) / (v + 1e-9))

    # Apply ZSCORE to the price momentum component to standardize across assets
    # Smooth with a 60-bar window to reduce turnover and filter high-frequency noise
    return SMA_CN(ZSCORE(price_diff) * vol_spread, 60, 2)