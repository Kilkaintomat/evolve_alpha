from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core components for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP divergence
    # Measures the pressure/premium of execution relative to volume-weighted average.
    # This is a mean-reversion indicator with lower correlation to trend-following.
    vwap_divergence = (close - vwap) / close

    # 2. Volatility normalization
    # Reduces sensitivity to volatility spikes which often break simple trend signals.
    vol_norm = vwap_divergence / (TS_STD(ret, 20) + 1e-9)

    # 3. Macro-context conditioning
    # Uses the correlation with USDRUB to rotate the style exposure.
    macro_weight = CORR(ret, usdrub, 40)
    raw_signal = vol_norm * macro_weight

    # 4. Smoothing for turnover reduction
    # DECAYLINEAR provides a stable memory of the signal, reducing churn.
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # 5. Cross-sectional ranking and normalization
    # Converts the raw signal into a clean rank suitable for the beta-neutral book.
    # ZSCORE ensures the factor is well-behaved for optimization constraints.
    return ZSCORE(RANK(smoothed_signal))