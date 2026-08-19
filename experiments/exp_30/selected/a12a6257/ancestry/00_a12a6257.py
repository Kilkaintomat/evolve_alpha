from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure calculations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # Overnight gap calculation (open vs prev_close)
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)

    # Non-linear volume filter: using exp to dampen high volume shocks more effectively
    # This filters out noise-driven gaps while keeping structural ones
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = (volume / (avg_vol + 1e-9)).clip(0, 5)
    vol_filter = 1.0 / (1.0 + volume_ratio.pow(0.5))

    # Parkinson volatility: (log(high/low))^2 proxy to normalize signal by intraday range
    # This prevents the gap reversal from over-reacting to stocks with inherently wide ranges
    parkinson_vol = (high / (low + 1e-9)).rolling(20).mean()
    
    # Interaction: Gap reversal conditioned by non-linear volume and volatility
    # Bet against the gap inversely proportional to the volatility and volume noise
    raw_signal = -1.0 * gap / (parkinson_vol * (1.0 / vol_filter))

    # Smooth with 150-bar DECAYLINEAR to enforce long-term persistence
    # This reduces signal churn (turnover penalty) and improves RankIC stability
    smoothed_signal = DECAYLINEAR(raw_signal, 150)

    # Final cross-sectional ZSCORE rank for portfolio construction
    return ZSCORE(smoothed_signal)