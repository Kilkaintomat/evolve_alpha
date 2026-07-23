from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations.
    # c: close price, v: volume, vw: vwap, fx: usdrub context.
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # Divergence between close and vwap captures microstructure pressure.
    # Using a 90-day window for smoothing to reduce signal noise.
    div = (c - vw) / (vw + 1e-12)
    
    # Volume-weighting the divergence to capture conviction in price moves.
    vol_ma = TS_MEAN(v, 90)
    conviction = div * (v / (vol_ma + 1e-12))

    # Applying heavy decay smoothing (90 days) to ensure the signal is slow and smooth.
    # This drastically reduces turnover and improves rank-autocorrelation.
    smoothed = DECAYLINEAR(conviction, 90)

    # Macro-conditioning: scaling by the 90-day trend of USDRUB.
    # This helps the model adapt to different volatility and FX regimes.
    fx_trend = (fx / SHIFT(fx, 90)) - 1.0
    conditioned = smoothed * fx_trend.fillna(0).clip(-1, 1)

    # Returning ZSCORE to neutralize cross-sectional outliers.
    return ZSCORE(conditioned.fillna(0))