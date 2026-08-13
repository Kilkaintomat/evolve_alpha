from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary market context for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div_y = panel['div_yield'].unstack('secid')
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Faster residual momentum: 60-day window captures transient regime persistence
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    smoothed_resid = DECAYLINEAR(resid_ret, 60)

    # 2. Microstructure/Liquidity: Parkinson volatility proxy for risk-adjusted ranking
    # Parkinson range provides robust information about range-based volatility
    parkinson = (np.log(h / l) ** 2)
    liq_adj = TS_MEAN(parkinson, 20)

    # 3. Dividend Seasonality: Relative dividend yield signal
    # Dividend yield is a structural anomaly on MOEX, providing a non-momentum source of alpha
    div_signal = ZSCORE(div_y)

    # 4. Composite Alpha with liquidity filter and dividend bias
    # Additive ranking helps diversify the factor source and keeps style_max_corr low
    alpha_raw = RANK(smoothed_resid) - (RANK(liq_adj) * 0.4) + (RANK(div_signal) * 0.3)

    # 5. Final RANK enforces cross-sectional stability essential for long-only execution
    return RANK(alpha_raw)