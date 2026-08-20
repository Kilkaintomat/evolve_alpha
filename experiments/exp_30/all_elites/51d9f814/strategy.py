from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Corwin-Schultz proxy: log ratio of high/low measures microstructure spread
    # Use a longer window to ensure it captures structural friction rather than noise
    spread_proxy = (LOG(high / low)) ** 2

    # Calculate abnormal volume to condition the liquidity friction
    # Higher-than-average volume during high spread usually indicates significant liquidity-taking
    avg_vol = TS_MEAN(volume, 60)
    abnormal_vol = volume / (avg_vol + 1e-9)

    # Combine spread and volume to identify liquidity-driven reversal opportunities
    # We want to bet against stocks with high microstructure noise combined with high relative volume
    liquidity_reversal = -1.0 * spread_proxy * abnormal_vol

    # Apply DECAYLINEAR to enforce longer-term persistence (90 bars)
    # This drastically reduces signal churn compared to the 20-bar EMA
    smoothed_signal = DECAYLINEAR(liquidity_reversal, 90)

    # Return ZSCORE to provide cross-sectional ranking
    # ZSCORE ensures that we extract the relative ordinal signal cleanly
    return ZSCORE(smoothed_signal)