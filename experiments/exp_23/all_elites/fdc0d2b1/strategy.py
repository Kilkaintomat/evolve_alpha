from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro data for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-residualization: isolate stock-specific alpha
    # Estimate trailing 250-day beta to remove market exposure
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure signals: Overnight gap and VWAP deviation
    # gap captures jump risk; flow_pressure captures institution-led accumulation
    gap = (o / c.shift(1)) - 1
    flow_pressure = (c / (vwap + 1e-8)) - 1

    # 3. Macro-regime conditioning: Interact signal with USDRUB trend
    # Normalizing by 20-day USDRUB delta to capture currency-linked regimes
    usd_trend = (usdrub / usdrub.shift(20)) - 1
    macro_signal = (gap + flow_pressure) * usd_trend

    # 4. Range-based scaling: Normalize by high-low range instead of return STD
    # This prevents suppression of volatility in high-alpha regimes
    range_val = h - l
    scaled_alpha = (macro_signal + resid_ret) / (range_val + 1e-8)

    # 5. Temporal smoothing: Apply 25-day DECAYLINEAR to balance turnover and responsiveness
    # Chosen to lower turnover while remaining faster than the 60-day parent window
    smooth_alpha = DECAYLINEAR(scaled_alpha, 25)

    # 6. Final cross-sectional ranking
    # Ensures uniform distribution for the long-only portfolio
    return RANK(smooth_alpha)