from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack pricing for alpha calculation
    # Using adj_close-derived returns and raw pricing for volatility context
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # REGBETA captures time-varying market beta to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt, 50)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # DECAYLINEAR gives more weight to recent observations, improving decay horizon
    mom = DECAYLINEAR(resid_ret, 20)
    
    # 2. Add Mean-Reversion Component
    # Replaced DELTA(1) with TS_MEAN(ret, 3) to capture persistent reversal
    # instead of just 1-bar noise; coefficient adjusted to -0.2 to balance signal
    rev = -0.2 * TS_MEAN(ret, 3)
    signal = mom + rev

    # 3. Liquidity-Adjusted Volatility Scaling
    # Increased smoothing window from 5 to 20 to provide a more stable liquidity
    # baseline, reducing noise in the volatility scaling factor
    v_smooth = EMA(v, 20)
    vol_scale = (h - l) / (c * (v_smooth + 1e-9))

    # 4. Combine and Smooth
    # Increased final EMA span from 10 to 30 to significantly reduce signal churn
    # and improve the turnover_reg score, which is a major fitness drag
    raw = signal * vol_scale
    factor = EMA(raw, 30)

    # 5. Cross-sectional normalization
    # ZSCORE stabilizes the distribution across the liquid universe
    return ZSCORE(factor)