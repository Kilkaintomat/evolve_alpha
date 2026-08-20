from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using unstack to convert (begin, secid) to (begin, secid) wide format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use 120d EMA to smooth noise and reduce signal churn
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 126d baseline to capture regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    # Longer lookback promotes rank stability and reduces turnover
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Relative Volume Factor: Captures liquidity shocks
    # Normalizing volume by its mean to detect abnormal trading activity
    rel_vol = RANK(vol / (TS_MEAN(vol, 60) + 1e-9))

    # 5. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    # Using 120d mean baseline for broader microstructure anomaly detection
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 120))

    # 6. Composite Signal construction
    # Volatility scaler power reduced to 0.25 to prevent rank-jitter in extreme regimes
    raw_signal = (0.25 * trend + 0.25 * rel_vol - 0.25 * cs_spread - 0.25 * amihud_diverg) / (vol_term.pow(0.25) + 1e-9)

    # 7. Final ranking ensures cross-sectional distribution
    return RANK(raw_signal)