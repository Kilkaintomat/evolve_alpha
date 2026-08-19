from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Beta-residualization: compute trailing 250-bar beta to target idiosyncratic performance
    # This ensures the ranking reflects stock-specific skill rather than market exposure.
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Overnight vs Intraday decomposition
    # Capture gap-fill anomalies and microstructure pressure independently
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_ret = (c / o) - 1
    pressure = (c / v) - 1

    # 3. Combine components into a mean-reversion alpha
    # We target the residual return to strip out market beta
    raw_alpha = -(resi_ret + overnight_ret + intraday_ret + pressure)

    # 4. Parkinson range volatility normalization (120-bar window)
    # Longer lookback stabilizes the noise-scaling coefficient across market regimes.
    parkinson_vol = (h / (l + 1e-9)).rolling(120).mean()
    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)

    # 5. Low-pass filter for persistence
    # DECAYLINEAR(60) reduces churn and lowers the turnover regularizer penalty.
    smoothed_alpha = DECAYLINEAR(scaled_alpha, 60)

    # 6. Final cross-sectional ZSCORE to produce the ranking
    # ZSCORE ensures stable, continuous ordinal output across the cross-section.
    return ZSCORE(smoothed_alpha)