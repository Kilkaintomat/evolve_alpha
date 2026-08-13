from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Amihud Illiquidity (Ret / Value) to capture liquidity frictions
    # Amihud is a robust proxy for market impact, more stable than raw price pressure
    amihud = ret.abs() / (val + 1e-6)
    micro_signal = -RANK(amihud)

    # 2. Volatility Damping: 20-day Parkinson range for real-time regime adjustment
    # Parkinson is more efficient than standard-deviation based volatility
    prange = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_damp = 1.0 / (TS_MEAN(prange, 20) + 1e-6)

    # 3. Alpha Composite
    # Combining liquidity friction signal with short-term volatility normalization
    raw_alpha = micro_signal * vol_damp

    # 4. Macro-Regime Tilt: Trend-following component (USDRUB)
    # Adapts alpha to macro-regime shifts, historically lowering style correlation
    fx_trend = np.sign(usdrub / usdrub.shift(20) - 1.0)
    alpha_tilted = raw_alpha * fx_trend

    # 5. Smoothing: 180-day decay to enforce long-term stability and reduce turnover
    # Biasing the factor towards slow-moving structural liquidity anomalies
    alpha_smooth = DECAYLINEAR(alpha_tilted, 180)

    # 6. Beta-neutralization
    # Isolate idiosyncratic skill by removing market exposure
    beta = REGBETA(ret, mkt, 60)
    factor = alpha_smooth - (beta.shift(1) * mkt)

    # 7. Final cross-sectional ranking
    # Stabilizing the output for a long-only book with minimal churn
    return RANK(factor)