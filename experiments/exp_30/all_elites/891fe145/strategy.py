from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    close_lag = close.shift(1)

    # Calculate overnight gap as a reversal signal
    # Inverting the sign (-1.0) because gap momentum often mean-reverts
    gap = (open_p - close_lag) / close_lag.replace(0, 1e-6)
    
    # Measure abnormal volume to condition the signal strength
    # High volume during gap-opens often signals institutional participation
    avg_vol = TS_MEAN(volume, 60)
    abnormal_vol = volume / (avg_vol + 1e-9)

    # Combine gap reversal with liquidity conditioning
    # Reversal target: -1.0 * gap * volume_weight
    raw_signal = -1.0 * gap * abnormal_vol

    # Use DECAYLINEAR (90) to force longer-term signal persistence
    # This reduces turnover and helps mitigate the 3bp commission lag impact
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # Normalize via ZSCORE to generate cross-sectional ranking
    # Ensures the factor is neutral across the liquidity pool
    return ZSCORE(smoothed_signal)