from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure and flow analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Exogenous macro regime indicator

    # 1. Price Pressure: Quantify intraday liquidity imbalance to capture alpha
    # Ratio of close to VWAP identifies institutional price-taking pressure
    pressure = (close / vwap) - 1

    # 2. Abnormal Volume: Detect high-conviction events using a 60-bar trend
    # Normalizing volume against its own mean highlights liquidity shocks
    vol_avg = TS_MEAN(volume, 60)
    abnormal_vol = volume / (vol_avg + 1e-9)

    # 3. Macro Modulation: Include USDRUB trend to bias signals toward regime-resilient names
    # The trend is measured by the change in the FX rate over 20 bars
    macro_trend = (usdrub / usdrub.shift(20)) - 1
    
    # 4. Integrate components into a signal: Pressure * Volume * Macro Tilt
    # This interaction prioritizes names where price dislocation is supported by high flow
    raw_signal = pressure * abnormal_vol * macro_trend

    # 5. Apply persistence via decay-linear filter to reduce churn
    # 40-bar decay window balances information retention and turnover costs
    smoothed = DECAYLINEAR(raw_signal, 40)

    # 6. Final cross-sectional normalization for book neutrality
    # Rank ensures the factor remains robust even when market conditions shift
    return ZSCORE(RANK(smoothed))