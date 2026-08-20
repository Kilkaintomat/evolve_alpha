from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SLOPE_T, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction, reduced to 60d for regime responsiveness
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Residual Trend: Using SLOPE_T over 252 days for structural trend
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_slope = RANK(SLOPE_T(res_ret, 252))

    # 3. Overnight Gap: New mechanism capturing microstructure inefficiencies
    gap = RANK((o - c_prev) / c_prev.replace(0, 1e-9))

    # 4. Macro-Conditioning: Interaction with USDRUB 60-day trend
    usd_regime = SIGN((usdrub / usdrub.shift(60)) - 1.0)
    conditioned_trend = trend_slope * usd_regime

    # 5. Amihud Liquidity-Divergence: 60d baseline for localized institutional pressure
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 60))

    # 6. Composite signal
    # Weights rebalanced: increased emphasis on gap and trend, minimized microstructure noise
    raw_signal = (0.4 * conditioned_trend + 0.3 * gap - 0.15 * cs_spread - 0.15 * amihud_diverg)

    # 7. Smoothing: EMA on rank to stabilize and reduce turnover costs
    # High rank-autocorr goal (>0.9) to keep turnover regularizer controlled
    final_rank = RANK(raw_signal)
    return EMA(final_rank, 5)