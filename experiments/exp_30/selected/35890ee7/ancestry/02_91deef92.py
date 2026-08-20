from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Overnight vs Intraday decomposition to capture gap-specific anomalies
    # Overnight gap (prev close to open) often behaves differently than intraday moves
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_ret = (c / o) - 1

    # 2. VWAP-Close divergence as a proxy for institutional execution pressure
    # This captures microstructure friction that is less correlated with pure momentum
    pressure = (c / v) - 1

    # 3. Combine reversal components with a contrarian bias
    # We bet against recent trends and pressure; negative sign indicates mean reversion
    raw_alpha = -(overnight_ret + intraday_ret + pressure)

    # 4. Parkinson range volatility normalization
    # High/Low ratio captures daily volatility regimes to dampen noise in the signal
    parkinson_vol = (h / l).rolling(20).mean()
    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)

    # 5. Low-pass filter for persistence
    # DECAYLINEAR(90) smooths the signal to reduce turnover and transaction costs
    smoothed_alpha = DECAYLINEAR(scaled_alpha, 90)

    # 6. Final cross-sectional ZSCORE to produce the ranking
    # ZSCORE ensures stable ordinal output across the cross-section
    return ZSCORE(smoothed_alpha)