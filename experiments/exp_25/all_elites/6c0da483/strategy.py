from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    # Parkinson Range provides a more robust estimate of daily volatility than simple price changes
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    close = panel['close'].unstack('secid')

    # Calculate Parkinson Range: (log(H/L)^2) / (4 * ln(2))
    # This captures microstructure volatility and is less noisy than close-to-close returns
    parkinson_vol = (LOG(high / low) ** 2) / (4 * 0.693147)

    # Smooth volatility and volume inputs to reduce signal churn
    # Using a 60-bar window aligns with institutional rebalancing cycles
    smoothed_vol = EMA(parkinson_vol, 60)
    smoothed_vol_ratio = smoothed_vol / EMA(smoothed_vol, 120)

    # Abnormal volume acts as a filter to ensure liquidity availability
    # We only want to trade volatility anomalies where there is sufficient volume
    rel_volume = volume / EMA(volume, 60)

    # Construct liquidity-conditioned volatility factor
    # High-volatility, lower-liquidity names often exhibit larger microstructure frictions
    # We take the negative because excessive volatility often precedes underperformance (lottery effect)
    raw_signal = -1.0 * smoothed_vol_ratio * ZSCORE(rel_volume)

    # Cross-sectional normalization stabilizes the ranking for the long-only book
    # RANK is robust to outliers compared to ZSCORE and prevents extreme values in small samples
    factor = RANK(raw_signal)

    return factor