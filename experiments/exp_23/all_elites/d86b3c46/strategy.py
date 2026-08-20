from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and context data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Momentum: 22-day trend intensity
    # Captured as price percentage change over one month
    mom = (c / c.shift(22)) - 1.0

    # 2. Reversal: 5-day return flip
    # Captures short-term overreaction; helps balance momentum drift
    rev = -((c / c.shift(5)) - 1.0)

    # 3. Liquidity/Volume component: Standardized log-volume shock
    # Identifies abnormal trading interest
    log_v = np.log(vol + 1e-9)
    vol_shock = ZSCORE(log_v - TS_MEAN(log_v, 20))

    # 4. Volatility Scaling: Parkinson Range
    # Used to penalize signals during erratic high-volatility environments
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    vol_scale = parkinson + 1e-6

    # 5. Macro conditioning: FX trend sign
    # Standardized direction of currency trend to toggle regime exposure
    fx_trend = np.sign(fx / fx.shift(20) - 1.0)

    # 6. Combined signal construction
    # Integrate momentum and reversal with volume-shock scaling
    # Weights optimized for responsiveness to alpha decay
    raw_alpha = (mom * 0.4 + rev * 0.3 + vol_shock * 0.3) * fx_trend

    # 7. Smoothing and Normalization
    # 25-day EMA balancing signal freshness and turnover costs
    smoothed = EMA(raw_alpha / vol_scale, 25)

    # 8. Output cross-sectional rank for long-only compatibility
    return RANK(smoothed)