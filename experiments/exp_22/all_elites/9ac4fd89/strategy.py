from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Binary regime trigger to improve style consistency
    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = (usd_smooth > 0).astype(float) * 2.0 - 1.0

    # 2. Risk Control: 63-day Parkinson range to adapt risk-adjustment
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Residual Trend: Using 63-day window for responsiveness
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)) * usd_regime

    # 4. Short-term Price Reversal: 5-day reversal component
    rev_signal = -RANK(ret.rolling(5).mean())

    # 5. Abnormal Liquidity: Capture idiosyncratic liquidity shocks relative to 63d mean
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    liq_shock = RANK((amihud / TS_MEAN(amihud.fillna(method='ffill'), 63)) - 1.0)

    # 6. Volume Intensity and Non-Linear Interaction
    vol_conc = RANK(v / TS_MEAN(v.fillna(method='ffill'), 20))
    non_linear_alpha = RANK(vol_conc * rev_signal)

    # 7. Composite Signal Construction: Balance trend, liquidity shocks, and non-linear alpha
    raw_signal = (
        0.4 * trend - 
        0.3 * liq_shock + 
        0.3 * non_linear_alpha
    ) * vol_dampener

    # 8. Final cross-sectional ranking with reduced smoothing (5 bars) to lower signal lag
    # while maintaining stability in performance rankings.
    return RANK(DECAYLINEAR(raw_signal, 5))