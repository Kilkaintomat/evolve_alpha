from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Overnight Gap with Parkinson-range volatility adjustment
    # Normalizing with range-based volatility helps compare gap significance across regime shifts
    range_vol = (high - low) / (close + 1e-9)
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_normalized = gap / (TS_MEAN(range_vol, 40) + 1e-9)

    # 2. VWAP divergence filtered by abnormal volume
    # Multiplicative filter: only trust divergence if supported by volume deviation
    adv60 = TS_MEAN(volume, 60)
    abn_vol = volume / (adv60 + 1e-9)
    vwap_divergence = ((close - vwap) / (vwap + 1e-9)) * abn_vol

    # 3. Apply decay to components separately using 35-day window
    # 35 matches the observed IC decay horizon to minimize signal diffusion
    gap_signal = DECAYLINEAR(gap_normalized, 35)
    pressure_signal = DECAYLINEAR(vwap_divergence, 35)

    # 4. Integrate components using additive rank to ensure robustness
    # Rank summation protects against idiosyncratic outliers dominating the cross-section
    raw_alpha = RANK(gap_signal) + RANK(pressure_signal)

    # 5. Return the cross-sectional rank of the combined signal
    return RANK(raw_alpha)