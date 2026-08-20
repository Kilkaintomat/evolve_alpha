from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Alpha: VWAP divergence with adaptive volume scaling
    vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val.rolling(20).mean())

    # 2. Overnight Gap Strategy: Capture return from overnight jump (Open/Close_prev)
    # Overnight gap often captures different information than intraday trend
    gap = (open_p / close.shift(1) - 1.0)

    # 3. Residual Trend Component: Decay-weighted momentum (90-day)
    # Shifting from 252 to 90 improves responsiveness to recent trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. Dynamic Volatility Normalization: Decay-weighted Parkinson range
    # Replacing static mean with decay-weighting for better responsiveness to shocks
    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_regime = DECAYLINEAR(parkinson, 60)

    # 5. Composite Signal Construction: Balance momentum, gaps, and microstructure
    # Including gap return adds a unique non-momentum signal source
    raw_signal = (0.7 * momentum) + (0.3 * gap) - (0.2 * vwap_div)

    # 6. Scaling: Normalize by decay-adjusted vol_regime for consistent quality
    scaled_signal = raw_signal / (np.sqrt(vol_regime) + 1e-6)

    # 7. Liquidity Filter: Use relative turnover rank to ensure institutional accessibility
    liq_score = RANK(val.rolling(60).median())
    final_signal = scaled_signal * (liq_score > 0.05)

    # Final cross-sectional normalization provides stable ranking
    return ZSCORE(final_signal)