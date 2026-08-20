from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Parkinson Volatility normalization to measure intraday pressure
    # Parkinson range uses high/low to infer volatility more robustly than close/vwap
    parkinson_vol = np.log(h / (l + 1e-9))**2
    # Normalized range captures intraday intensity relative to recent history
    range_pressure = parkinson_vol / (parkinson_vol.rolling(10).mean() + 1e-9)

    # 2. Non-linear Liquidity Filter: Log-dampened Amihud
    # Using log(1+x) makes the filter less sensitive to extreme liquidity spikes
    amihud = (ret.abs()) / (value + 1e-9)
    liquidity_weight = 1.0 / np.log1p(amihud * 1000.0)

    # 3. Macro-Conditioning: Continuous USDRUB rate-of-change trend
    # Replacing binary SIGN with rate-of-change provides finer regime intensity adjustments
    usdrub_roc = (usdrub - usdrub.shift(20)) / (usdrub.shift(20) + 1e-9)

    # 4. Signal Construction: combine intraday range pressure with liquidity weights
    # Multiplying by trend captures regime-dependent mean reversion
    raw_signal = RANK(range_pressure) * liquidity_weight * usdrub_roc

    # 5. Persistence Enforcement: Reduced decay to 12 bars
    # Faster decay reduces autocorrelation (currently 0.979) and improves turnover efficiency
    smoothed_alpha = DECAYLINEAR(raw_signal, 12)

    # 6. Final cross-sectional ranking
    # Aligning signal with cross-sectional ranks ensures stability for long-only books
    return RANK(smoothed_alpha)