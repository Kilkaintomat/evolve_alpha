from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract base features
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic Momentum: Isolate idiosyncratic component (60-bar window)
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 2. Microstructure: Z-scored VWAP divergence as a mean reversion proxy
    # Using ZSCORE ensures cross-sectional robustness
    vwap_div = ZSCORE((close / (vwap + 1e-6)) - 1.0)

    # 3. Overnight Gap: Capture information diffusion from close to open
    # This provides a non-momentum source of alpha
    gap = (open_p / close.shift(1)) - 1.0

    # 4. Liquidity-Risk Premium: Normalize residual return by turnover
    # Using a 20-bar Amihud filter for faster adaptation to liquidity shocks
    amihud = (ret.abs() / (val + 1e-10)).rolling(20).median()
    liq_risk = resid_ret * RANK(-amihud)

    # 5. Combined Alpha: Momentum, Gap, and VWAP Divergence
    # Balance components to minimize style overlap
    raw_signal = 0.5 * momentum + 0.3 * gap - 0.2 * vwap_div + 0.5 * liq_risk
    
    # 6. Final normalization and cross-sectional transformation
    # ZSCORE keeps the distribution stable for the long-only book
    return ZSCORE(raw_signal)