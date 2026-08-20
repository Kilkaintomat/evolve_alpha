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
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread smoothed over 120 days for persistence.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 120))

    # 2. Volatility Dampener: Parkinson range scaled by 120-day EMA to provide stable risk-control.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 120)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 120-day lookback for stability.
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 120) + 1e-9), 120))

    # 4. Liquidity Shock: Amihud-style measure (ret/val) to capture institutional impact.
    # More robust than raw turnover as it relates movement to volume.
    amihud = RANK(ret.abs() / (val + 1e-9))
    
    # 5. Macro-conditioning: Using USDRUB 60d trend to capture regime sensitivity.
    usd_trend = np.sign(usdrub.diff(60))

    # 6. Composite Signal Construction: Weights balanced to favor trend persistence.
    # Using usd_trend as a multiplier to condition the alpha on FX regime shifts.
    raw_signal = (
        0.50 * trend - 
        0.25 * cs_spread - 
        0.25 * amihud
    ) * vol_dampener * usd_trend

    # 7. Final cross-sectional ranking ensures stability of the long-only long-short book.
    return RANK(raw_signal)