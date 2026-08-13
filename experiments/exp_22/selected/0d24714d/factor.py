from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary primitives
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, np.nan)
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Regime conditioning: Use sign of macro trend to filter signal direction
    # Captured as the 63-day trend of USDRUB to align with market regime
    macro_trend = np.sign(usdrub / usdrub.shift(63) - 1.0)

    # 2. Microstructure: Amihud illiquidity normalized by median
    # Prevents outliers in illiquidity from dominating the cross-section
    illiquidity = abs(adj_c.pct_change()) / (val + 1e-6)
    median_illiquidity = illiquidity.rolling(60).median()
    norm_illiquidity = illiquidity / (median_illiquidity + 1e-9)
    micro_signal = -RANK(norm_illiquidity) * macro_trend

    # 3. Momentum: Volatility-dampened 20-day return
    # Use Parkinson range as a proxy for intraday volatility to dampen signal on unstable stocks
    parkinson_vol = np.log(h / l + 1e-6) ** 2
    dampener = EMA(parkinson_vol, 20).pow(0.5)
    ret_20d = (adj_c / adj_c.shift(20)) - 1.0
    mom_signal = RANK(ret_20d / (dampener + 1e-9))

    # 4. Sentiment: Z-scored overnight gap for mean reversion
    gap = (o / c.shift(1)) - 1.0
    sentiment = ZSCORE(gap)

    # 5. Composite signal combined and smoothed
    # Additive components for information density, EMA(10) for tighter churn control
    raw_signal = micro_signal + mom_signal + sentiment
    
    # Return Z-scored factor with EMA(10) smoothing to maintain rank stability
    return EMA(ZSCORE(raw_signal), 10)