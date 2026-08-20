from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, EMA, TS_STD, ZSCORE, TS_CORR, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and liquidity data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Corwin-Schultz spread proxy: Identifies friction through log variance of ranges
    # Increased to 10-day EMA to capture persistent market friction
    h_lo = (np.log(h / lo))**2
    spread = EMA(h_lo, 10)

    # 2. Lead-Lag mechanism: Capture institutional information diffusion
    # Correlation of individual asset returns to lagged market returns
    lead_lag = TS_CORR(ret, SHIFT(mkt_ret, 1), 20)

    # 3. Momentum trend estimation with rank-based liquidity filtering
    # Using RANK to ensure signal stability and prevent liquidity spikes
    mom = EMA(ret, 20)
    liq_adj = mom / (RANK(turnover) + 1e-9)

    # 4. Volatility-of-Volatility term to penalize lottery/unstable stocks
    # Helps improve the Martin ratio by avoiding high-variance of price ranges
    vol_of_vol = TS_STD(TS_STD(ret, 10), 20)

    # 5. Composite signal with multiplicative microstructure penalty
    # Combining trend, lead-lag, and liquidity, penalized by spread and vol-of-vol
    raw_signal = ZSCORE(liq_adj * lead_lag / ((spread + 1e-9) * (vol_of_vol + 1e-9)))

    # 6. Volatility dampening: Normalize factor variance
    vol_damp = TS_STD(ret, 20)
    dampened_factor = raw_signal / (vol_damp + 1e-9)

    # 7. Final smoothing: Increased decay to 65 to combat signal turnover
    # Lower churn reduces regularizer penalty and improves fitness stability
    return DECAYLINEAR(dampened_factor, 65)