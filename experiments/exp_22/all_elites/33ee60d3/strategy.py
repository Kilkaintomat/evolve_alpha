from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Stable Beta-neutral residual return
    # Using 252d to minimize churn while capturing long-term market relationship
    beta = REGBETA(ret, mkt, 252).shift(1)
    res_ret = ret - beta * mkt

    # 2. Path quality: Volatility-adjusted return momentum
    # Scaling momentum by the inverse of local volatility to prioritize stable trends
    vol_scaler = TS_STD(res_ret, 40)
    trend = EMA(res_ret, 40) / (vol_scaler + 1e-9)

    # 3. Amihud Illiquidity filter: Institutional flow proxy
    # Captures price impact per unit of ruble turnover for institutional signal
    amihud = (res_ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
    liq_factor = RANK(EMA(amihud, 60))

    # 4. Continuous Macro Regime Filter (USDRUB)
    # Smoothed mapping of currency trends to avoid binary regime-flip variance
    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_smooth * 100)

    # 5. Composite construction
    # Combine trend quality and liquidity, modulated by macro regime
    raw_alpha = usd_regime * (0.7 * RANK(trend) - 0.3 * liq_factor)

    # 6. Smooth the final output
    # Reduced window from 12 to 5 to improve responsiveness and decrease decay horizon
    return RANK(EMA(raw_alpha, 5))