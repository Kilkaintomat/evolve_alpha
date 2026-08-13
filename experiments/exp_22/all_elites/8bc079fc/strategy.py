from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market and price data
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-Residualization: Ensure alpha is market-neutral by removing beta exposure
    # Using 250-bar trailing window for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Overnight gap component
    gap = (o / c.shift(1)) - 1.0

    # 3. Liquidity proxy: Rank-based Amihud to normalize without outlier dominance
    amihud = RANK(res_ret.abs() / (val + 1e-6))

    # 4. Volatility Scaling: Parkinson Range Volatility (log(H/L)^2)
    # Captures intraday range risk more robustly than return std
    parkinson_vol = np.log((h / l) + 1e-6)**2
    
    # 5. Momentum: 20-day EMA of residual returns
    mom = EMA(res_ret, 20)

    # 6. Combined Signal Construction
    # Z-score and rank to maintain cross-sectional stability
    # Scale by inverse Parkinson volume for risk-balancing
    dampened_factor = ZSCORE(mom) * (1.0 - amihud) / (parkinson_vol + 1e-9)

    # 7. Macro-conditioning: Interaction with USDRUB trend (20-day EMA)
    usd_trend = ZSCORE(EMA(usdrub.pct_change(fill_method=None), 20))
    macro_factor = (dampened_factor + RANK(gap)) * usd_trend

    # 8. Smoothing: 5-day decay to improve responsiveness to short-term signals
    # Shorter window reduces lag and improves RankIC stability
    return DECAYLINEAR(macro_factor, 5)