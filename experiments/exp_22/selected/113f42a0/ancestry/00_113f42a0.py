from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime trend.
    # Captures broad regime shifts to modulate momentum exposure.
    log_usd = np.log(usdrub)
    usd_delta = DELTA(log_usd, 252)
    usd_regime = EMA(usd_delta, 60)

    # 2. Volatility Dampener: Parkinson range smoothed over 120 days for regime-adjusted scaling.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 120)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 120-day lookback.
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = (res_ret / (TS_STD(res_ret, 120) + 1e-9)) * SIGN(usd_regime)

    # 4. Idiosyncratic Risk Component: Residual volatility filter.
    # Penalizes names with excessive idiosyncratic noise.
    res_vol = TS_STD(res_ret, 60)
    vol_penalty = RANK(res_vol)

    # 5. Abnormal Amihud Liquidity Shock.
    # Captures idiosyncratic liquidity shocks relative to historical norms.
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    amihud_norm = (amihud / TS_MEAN(amihud, 60)) - 1.0
    liq_shock = RANK(amihud_norm)

    # 6. Volatility-Adjusted Gap Component: Weighted by relative volume.
    # Captures institutional informational impact using volume context.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    rel_vol = v / (TS_MEAN(v, 20) + 1e-9)
    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9) * rel_vol)

    # 7. Composite Signal Construction: Smoothed for turnover reduction.
    raw_signal = (
        0.4 * RANK(trend) + 
        0.3 * gap_signal - 
        0.15 * liq_shock -
        0.15 * vol_penalty
    ) * vol_dampener

    # WMA_CN smoothing to stabilize ranking updates and lower execution costs.
    smoothed_signal = WMA_CN(raw_signal, 10)

    # Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(smoothed_signal)