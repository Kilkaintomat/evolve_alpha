from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional alignment
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Smoothed Macro-Regime Indicator: Use tanh to provide continuous scaling
    # Prevents binary flips causing extreme turnover in the momentum component
    def get_smooth_trend(series, window=126):
        delta = series.diff(window)
        std = series.rolling(window).std()
        return np.tanh(delta / (std + 1e-9))

    macro_regime = (get_smooth_trend(usdrub) + get_smooth_trend(brent)) / 2.0

    # 2. Residual Momentum with Path-Quality Filter
    # Scaling the trend by the inverse volatility (Sharpe-ratio style) improves trend quality
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_vol = TS_STD(res_ret, 252)
    trend_signal = RANK(EMA(res_ret, 252) / (trend_vol + 1e-9)) * macro_regime

    # 3. Parkinson persistence: Volatility scaling to dampen signal in high-vol regimes
    # Using a 252-day baseline ensures long-term structural stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = RANK(EMA(park, 60) / (EMA(park, 252) + 1e-9))

    # 4. Liquidity-weighted Volume Trend
    # Identifying institutional flow pressure with slow 126-day baseline
    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))

    # 5. Composite construction: combine momentum with volume and vol-regime dampener
    # Weights balanced to emphasize persistent momentum and volume flow, penalized by vol
    raw_signal = (0.7 * trend_signal + 0.3 * vol_trend) / (vol_dampener + 1.0)

    # 6. Final ranking: produce continuous cross-sectional signal
    return RANK(raw_signal)