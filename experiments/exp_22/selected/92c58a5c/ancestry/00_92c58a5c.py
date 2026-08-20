from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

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
    cs_spread = ZSCORE(DECAYLINEAR(hl_ratio, 60))  # Changed to ZSCORE for better cross-sectional stability.

    # 2. Risk Control: 60-day EMA of Parkinson range to provide stable cross-sectional risk control.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 60)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback for stability.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = ZSCORE(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))

    # 4. Liquidity: Amihud illiquidity divergence (60d) to capture microstructure frictions.
    amihud = ret.abs() / vol
    liq_diverge = ZSCORE(amihud - TS_MEAN(amihud, 60)) # Normalized using ZSCORE to avoid level-bias.

    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
    vwap_pressure = ZSCORE(c / vwap.replace(0, 1e-9) - 1.0)

    # 6. Gap Component: Overnight return to capture idiosyncratic news impact.
    gap = (o / c.shift(1)) - 1.0
    gap_signal = ZSCORE(DECAYLINEAR(gap, 60))

    # 7. Non-linear ensemble: Using a volatility-dampened composite to reduce style crowding.
    # The ensemble is now ZSCORE-based to ensure no single factor dominates by scale.
    raw_signal = vol_dampener * (0.30 * trend + 0.20 * gap_signal - 0.15 * cs_spread - 0.15 * vwap_pressure - 0.20 * liq_diverge)

    # 8. Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(raw_signal)