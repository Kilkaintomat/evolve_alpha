from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap with opening liquidity filter
    # Only trust gaps accompanied by high opening volume relative to median turnover
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    adv60 = TS_MEAN(volume, 60)
    volume_weight = volume / (adv60 + 1e-9)
    gap_filtered = gap * volume_weight

    # 2. VWAP divergence
    # Mean-reversion pressure relative to benchmark
    range_vol = (high - low) / (close + 1e-9)
    vwap_divergence = (close - vwap) / (vwap + 1e-9)

    # 3. Macro-conditioning tilt
    # Capture sensitivity to FX volatility regimes
    fx_corr = CORR(ret, usdrub.diff(), 60)

    # 4. Integrate components with longer decay window (90 bars)
    # Matches longer-term structural regimes and reduces turnover
    gap_signal = DECAYLINEAR(gap_filtered, 90)
    pressure_signal = DECAYLINEAR(vwap_divergence, 90)

    # 5. Combined alpha with macro tilt
    # Ensure robustness by using ranking before applying macro sensitivity
    raw_alpha = (RANK(gap_signal) + RANK(pressure_signal)) * fx_corr

    # 6. Return the cross-sectional rank
    # Normalize output for long-only book harness
    return RANK(raw_alpha)