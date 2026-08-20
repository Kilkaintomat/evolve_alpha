from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Smoothed with EMA(20) to reduce high-frequency noise and churn
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Regime: Parkinson range ratio
    # Used to gauge structural volatility shifts rather than pure noise
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Beta-neutralized momentum
    # 60-day window for persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect Penalty: Suppress extreme outbursts
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 5. Liquidity-weighted gap: Increased EMA(20) to favor persistency
    gap = (o / c.shift(1)) - 1.0
    gap_ema = EMA(gap, 20)
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap_ema) * RANK(rel_vol)

    # 6. Macro-Conditioned Tilt: USDRUB trend to gate signal intensity
    # Captures broad regime shifts in market environment
    usd_trend = (usd - usd.shift(60)) / usd.shift(60)
    macro_gate = 1.0 + np.sign(usd_trend) * 0.2

    # 7. Composite construction: Milder log-based dampener for volatility
    # Integrating macro_gate to improve consistency across regimes
    dampener = 1.0 / (np.log(vol_term_struct + 1.0) + 1.0)
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * dampener * macro_gate

    return RANK(raw_signal)