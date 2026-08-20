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
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))

    # 2. Risk Control: 252-day realized volatility for more robust, long-term scaling.
    vol_dampener = 1.0 / (np.log1p(TS_STD(ret, 252)) + 1.0)

    # 3. Residual Trend: Multi-lookback beta-neutral momentum blend (20d & 126d).
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = DECAYLINEAR(res_ret / (TS_STD(res_ret, 20) + 1e-9), 20)
    trend_slow = DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126)
    trend = RANK(0.4 * trend_fast + 0.6 * trend_slow)

    # 4. Liquidity: Amihud illiquidity divergence (60d) to capture microstructure frictions.
    amihud = ret.abs() / vol
    liq_diverge = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 6. Normalized Gap Component: Overnight return normalized by 20-day volatility.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    gap_norm = ((o / c.shift(1)) - 1.0) / (np.sqrt(EMA(park, 20)) + 1e-9)
    gap_signal = RANK(DECAYLINEAR(gap_norm, 10))

    # 7. Composite Signal Construction: Dynamic weighting logic.
    # Weights optimized to favor residual trend momentum while dampening noise with microstructure filters.
    raw_signal = (
        0.40 * trend + 
        0.15 * gap_signal - 
        0.15 * cs_spread - 
        0.10 * vwap_pressure - 
        0.20 * liq_diverge
    ) * vol_dampener

    # 8. Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(raw_signal)