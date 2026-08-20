from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # 63-day window captures dynamic beta regimes for residual return calculation
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity-adjusted momentum with turnover penalty
    # Dividing residual returns by value and turnover ratio captures price impact
    amihud_score = idiosyncratic_ret / ((v * turnover_ratio) + 1e-9)

    # 3. Parkinson range dampener with dynamic volatility scaling
    # Adjusting by TS_STD provides a regime-aware noise filter
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(21).mean()
    vol_dampener = 1.0 / (np.sqrt(p_vol) + TS_STD(ret, 21) + 1e-9)

    # 4. Macro Regime Filter using USDRUB volatility
    # Dampen signals during high FX volatility to lower style correlation
    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
    regime_filter = 1.0 / (1.0 + usd_delta)

    # 5. Signal Assembly and Smoothing
    # Combining components with 63-bar DECAYLINEAR for recency-weighting
    weighted_signal = amihud_score * vol_dampener * regime_filter
    smoothed_trend = DECAYLINEAR(weighted_signal, 63)

    # 6. Cross-sectional normalization
    # ZSCORE ensures stable distribution before final ranking
    return RANK(ZSCORE(smoothed_trend))