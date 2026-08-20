from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, ZSCORE, EMA, DECAYLINEAR, TS_CORR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and market context
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz liquidity friction
    # Captured via high/low ratio to proxy bid-ask spread
    spread = (np.log(h / l) ** 2) / (np.log(2) * 2)
    liq_friction = ZSCORE(spread)

    # 2. Overnight Information Drift
    # Log-return from close to open captures overnight information diffusion
    overnight_drift = np.log(o / c_prev.fillna(method='ffill'))
    # Normalize by volatility to focus on abnormal gaps
    vol_norm_drift = overnight_drift / (TS_STD(overnight_drift, 20) + 1e-9)

    # 3. Liquidity Conviction
    # Use ZSCORE of turnover to weight the signal towards more liquid assets
    liq_conviction = ZSCORE(turnover)

    # 4. Idiosyncratic Alpha: Beta-residualized returns
    # Isolate stock-specific return using 60-bar rolling beta
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 5. Integrated Alpha Signal
    # Combine the residual alpha, liquidity friction, and overnight drift
    raw_alpha = ZSCORE(res_ret) - 0.3 * liq_friction + 0.4 * vol_norm_drift
    
    # Multiply by conviction to focus the alpha on liquid, accessible opportunities
    final_signal = raw_alpha * (1.0 + 0.2 * liq_conviction)

    # 6. Persistence Enforcement
    # Use a 30-bar decay window to reduce turnover and increase reactivity
    smoothed_alpha = DECAYLINEAR(final_signal, 30)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)