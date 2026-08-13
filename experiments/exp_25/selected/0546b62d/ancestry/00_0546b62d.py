from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Overnight Gap with Parkinson-range volatility adjustment
    # Range measures intraday volatility to normalize the gap signal
    range_vol = (high - low) / (close + 1e-9)
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_normalized = gap / (TS_MEAN(range_vol, 20) + 1e-9)

    # 2. VWAP divergence as a measure of micro-friction
    # Divergence between close and VWAP indicates exhaustion; normalized to RANK
    vwap_divergence = (close - vwap) / (vwap + 1e-9)

    # 3. Apply decay to components separately to balance signal lag
    # Longer 60-day decay for the gap adds persistence, while 20-day for divergence keeps it reactive
    gap_signal = DECAYLINEAR(gap_normalized, 60)
    pressure_signal = DECAYLINEAR(vwap_divergence, 20)

    # 4. Integrate components using additive rank to ensure robustness
    # Rank summation prevents single-component outliers from dominating the cross-section
    raw_alpha = RANK(gap_signal) + RANK(pressure_signal)

    # 5. Return the cross-sectional rank of the combined signal
    return RANK(raw_alpha)