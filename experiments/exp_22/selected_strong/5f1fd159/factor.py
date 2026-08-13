from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))

    # 2. Volatility Dampener: Parkinson range scaled by 20-day EMA to provide cross-sectional risk control.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback for stability.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))

    # 4. Liquidity Shock: Ratio of current turnover to 60-day median captures abnormal volume spikes.
    liq_shock = RANK(turnover / (TS_MEAN(turnover, 60).replace(0, 1e-9)))

    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 6. Gap Component: Overnight return to capture idiosyncratic news impact.
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 60))

    # 7. Composite Signal Construction: Weights chosen to balance momentum against liquidity frictions.
    # vol_dampener applied per-component or globally to suppress high-vol, unstable names.
    raw_signal = (
        0.25 * trend + 
        0.20 * gap_signal - 
        0.15 * cs_spread - 
        0.20 * vwap_pressure + 
        0.20 * liq_shock
    ) * vol_dampener

    # 8. Final cross-sectional ranking ensures stability of the long-only long-short book.
    return RANK(raw_signal)