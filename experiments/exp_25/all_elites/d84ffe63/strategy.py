from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Using 1e-9 to avoid division by zero; focuses on local mean-reversion
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Liquidity Filter: Amihud ratio (abs_ret / value)
    # Lower Amihud values indicate higher liquidity/lower impact costs
    # We invert this so higher liquidity results in higher weights
    amihud = (ret.abs()) / (value + 1e-9)
    liquidity_weight = 1.0 / (1.0 + amihud.rolling(20).mean())

    # 3. Trend: 60-day price return momentum
    # Captures longer-term structural momentum
    mom_60 = (c / c.shift(60)) - 1.0

    # 4. Macro-Conditioning: Signed trend of USDRUB
    # Replaces unstable CORR with a binary regime indicator
    usdrub_trend = SIGN(usdrub - usdrub.shift(60))

    # 5. Signal Construction: Combine price pressure and momentum with liquidity-weighting
    # Multiplying by liquidity_weight penalizes names with high slippage
    raw_signal = (RANK(price_pressure) + RANK(mom_60)) * usdrub_trend * liquidity_weight

    # 6. Persistence Enforcement: Reduced decay to 20 bars to lower autocorrelation
    # This prevents the signal from becoming stagnant and improves responsiveness
    smoothed_alpha = DECAYLINEAR(raw_signal, 20)

    # 7. Final cross-sectional ranking
    # Standard ranking aligns with the long-only constraints and reduces influence of extreme outliers
    return RANK(smoothed_alpha)