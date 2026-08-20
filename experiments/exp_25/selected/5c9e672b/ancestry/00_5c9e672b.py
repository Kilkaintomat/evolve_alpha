from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis, applying unstack to obtain time series per asset
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Opening Gap normalized by daily Parkinson volatility
    # Dividing by range vol (high-low/close) stabilizes signal against noise
    range_vol = (high - low) / (close + 1e-9)
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    # Filter gap by volume weight (turnover relative to 60-bar median)
    adv60 = TS_MEAN(volume, 60)
    volume_weight = volume / (adv60 + 1e-9)
    gap_signal = gap * volume_weight / (range_vol + 1e-9)

    # 2. VWAP divergence
    # Measures microstructure pressure, normalized as a rank to maintain cross-sectional consistency
    vwap_div = (close - vwap) / (vwap + 1e-9)

    # 3. Macro-conditioning based on FX correlation
    # Use CORR to capture sensitivity to currency regime; applied as a cross-sectional rank target
    fx_corr = CORR(ret, usdrub.diff(), 60)

    # 4. Integrate with 45-bar decay to balance turnover (target < 10x) vs signal freshness
    # Shorter window than previous 90-bar to track faster IC decay horizon
    gap_smoothed = DECAYLINEAR(gap_signal, 45)
    pressure_smoothed = DECAYLINEAR(vwap_div, 45)

    # 5. Combined alpha using scaled cross-sectional ranks
    # We apply the FX sensitivity as a weight factor rather than a raw multiplier
    raw_alpha = (RANK(gap_smoothed) + RANK(pressure_smoothed)) * (1.0 + fx_corr)

    # 6. Final cross-sectional ranking
    # Standardizing across the universe for the long-only book harness
    return RANK(raw_alpha)