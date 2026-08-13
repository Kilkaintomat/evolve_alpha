from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Intraday range-based mean reversion intensity
    # ZSCORE ensures range signals are comparable across the cross-section
    raw_range = ((h + l) / 2 - (h.shift(1) + l.shift(1)) / 2) * (h - l)
    range_sig = ZSCORE(raw_range / (v + 1e-9))

    # 2. Structural Confirmation: Price-Volume Correlation
    # Measures if price moves are sustained by volume to reduce signal-churn
    pv_corr = CORR(ret, v, 20)

    # 3. Macro Tilt: Beta to Brent oil moves
    # Captures exogenous macro style diversification using trailing correlation
    brent_ret = brent.pct_change(1)
    macro_tilt = TS_CORR(ret, brent_ret, 60)

    # 4. Tail Risk: Robust Parkinson-Vol normalized liquidity penalty
    # Use ZSCORE to scale volatility and liquidity penalties relative to peers
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    amihud_penalty = (ret.abs() / (v + 1e-9)).rolling(20).mean()
    vol_scaler = ZSCORE(parkinson * (1.0 + amihud_penalty))
    
    # 5. Signal Synthesis: Combine components, leveraging ZSCORE-normalized inputs
    # The synthesis uses rank-compatible scaling to dampen outliers
    raw_alpha = (range_sig * (1.0 + 0.5 * pv_corr) + 0.2 * macro_tilt) / (vol_scaler + 1e-9)
    
    # 6. Adaptive Smoothing: Reduced EMA window to 10 bars
    # Faster decay improves responsiveness to recent microstructure anomalies
    smoothed_alpha = EMA(raw_alpha, 10)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)