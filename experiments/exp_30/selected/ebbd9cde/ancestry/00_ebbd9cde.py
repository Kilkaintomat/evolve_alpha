from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Calculate overnight gap: (open - prev_close) / prev_close
    # This captures the price dislocation occurring during the non-trading session
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)

    # Normalize volume to identify abnormal trading intensity
    # A high ZSCORE of volume suggests high institutional involvement or liquidity events
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = volume / (avg_vol + 1e-9)
    
    # Mechanism: Reversal of overnight gap conditioned by volume-based liquidity
    # We bet against the gap, penalizing the signal when volume is abnormally high
    # This targets mean reversion while avoiding noise-heavy, high-volume regimes
    raw_signal = -1.0 * gap / (1.0 + volume_ratio)

    # Smooth the signal with a long-horizon DECAYLINEAR to improve persistence
    # Longer windows help address the 1.0-bar decay horizon problem and reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # Normalize via ZSCORE for cross-sectional ranking
    # Essential for stable portfolio construction in a 50-stock long-only universe
    return ZSCORE(smoothed_signal)