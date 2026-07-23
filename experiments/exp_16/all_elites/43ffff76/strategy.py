from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, TS_RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations; using wide format for vectorization.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic return: Using a 63-bar beta to isolate firm-specific performance.
    # A 63-bar window provides more stability than 21-bar windows, reducing noise in residual estimation.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity pressure: volume rank over 63 days.
    # Using TS_RANK ensures values are bounded [0,1], normalizing liquidity surges across assets.
    liq_pressure = TS_RANK(vol, 63)

    # 3. Intraday pressure: close/vwap ratio.
    # Captures execution-related price drift from the volume-weighted average price.
    intra_press = 1.0 - (close / (vwap + 1e-12))

    # 4. Multi-component composite using ZSCORE.
    # Scaling each component to unit variance ensures equal weighting in the additive blend,
    # preventing high-variance signals from skewing the cross-sectional ranking.
    raw_signal = ZSCORE(resid_ret) + ZSCORE(liq_pressure) + ZSCORE(intra_press)

    # 5. Long-term smoothing: 252-bar EMA.
    # This enforces the persistent, slow rank profile required to suppress turnover and stay within the 1-swap/day constraint.
    # The longer 252-day window is essential to reduce the excessive turnover noted in parent metrics.
    smoothed_signal = EMA(raw_signal, 252)

    # 6. Final normalization to rank for robust book construction.
    # RANK ensures stable distribution of weights across the cross-section.
    return RANK(smoothed_signal)