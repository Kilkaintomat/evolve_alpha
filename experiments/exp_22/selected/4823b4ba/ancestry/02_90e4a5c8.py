from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Liquidity interaction: volume-turnover conditioned friction
    rel_vol = vol / TS_MEAN(vol, 60)
    liquidity_pressure = RANK(cs_spread * rel_vol)

    # 3. Dynamic Volatility Scaling: Parkinson Range
    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (EMA(parkinson, 20).pow(0.5) + 1e-9)

    # 4. Residual Trend Component with Path Quality constraint
    # Use residual returns adjusted by trend stability (mean/std) to prioritize path consistency
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    res_ret_mean = EMA(res_ret, 60)
    res_ret_std = TS_STD(res_ret, 60)
    trend_signal = RANK(res_ret_mean / (res_ret_std + 1e-9))

    # 5. Overnight component: Sentiment divergence
    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 6. Composite construction: combine signals with dynamic scaling
    raw_signal = (0.4 * trend_signal + 0.4 * gap_signal - 0.2 * liquidity_pressure) * vol_scaler

    # 7. Smoothing: DECAYLINEAR with reduced window for higher signal responsiveness
    # Optimized window (20 bars) to balance turnover and information decay
    return RANK(DECAYLINEAR(raw_signal, 20))