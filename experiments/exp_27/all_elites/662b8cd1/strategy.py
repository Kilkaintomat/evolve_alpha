from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, CORR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    c_prev = c.shift(1)

    # Use 60-bar Parkinson volatility for robust scaling across market regimes
    parkinson_vol = (((np.log(h) - np.log(l))**2) / (4 * np.log(2))).rolling(60).mean().apply(np.sqrt) + 1e-9

    # 1. Microstructure: Normalized VWAP deviation (price pressure)
    vwap_pressure = (c - vwap) / (c + 1e-9) / parkinson_vol

    # 2. Institutional Conviction: Flow conviction component
    # Use 10-bar correlation to sense rapid flow changes
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    # SIGNEDPOWER amplifies strong conviction signals non-linearly
    flow_conviction = SIGNEDPOWER(CORR(ret, vol_norm, 10), 2)

    # 3. Overnight Risk Premia: Intraday gap reflection scaled by volatility
    gap = ((o / c_prev.clip(lower=1e-6)) - 1.0) / parkinson_vol

    # 4. Composite Alpha Generation: Re-balanced weighting to improve IC alignment
    # Higher weight on gap to correct for misaligned residual returns
    raw_signal = (0.4 * vwap_pressure + 0.6 * gap) * flow_conviction

    # 5. Temporal Smoothing: Reduced span to 30 to improve signal responsiveness
    # This balances turnover costs while maintaining necessary IC decay horizon
    smoothed = EMA(raw_signal, span=30)

    # 6. Final cross-sectional rank allows beta-neutral projection convergence
    return ZSCORE(RANK(smoothed))