from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, EMA, TS_STD, ZSCORE, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and liquidity data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')  # Daily volume / shares outstanding
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Corwin-Schultz spread proxy: Identifies friction through log variance of ranges
    # Using a 5-day EMA to track recent microstructure volatility
    h_lo = (np.log(h / lo))**2
    spread = EMA(h_lo, 5)

    # 2. Lead-Lag mechanism: Capture institutional information diffusion
    # Correlation of individual asset returns to lagged market returns
    lead_lag = TS_CORR(ret, SHIFT(mkt_ret, 1), 20)

    # 3. Momentum trend estimation with liquidity filtering
    mom = EMA(ret, 20)
    # Replace sensitive Amihud with turnover ratio; high turnover often signals liquidity availability
    liq_adj = mom / (turnover + 1e-9)

    # 4. Composite signal with multiplicative microstructure penalty
    # Combining trend, lead-lag information, and liquidity/spread penalty
    # Multiplicative interaction ensures the signal is dampened when market friction is high
    raw_signal = ZSCORE(liq_adj * lead_lag / (spread + 1e-9))

    # 5. Volatility dampening: Normalize factor variance
    # Protects against signal spikes during market crashes
    vol_damp = TS_STD(ret, 20)
    dampened_factor = raw_signal / (vol_damp + 1e-9)

    # 6. Final smoothing: Increased decay to 35 to combat signal turnover
    # Lower churn reduces regularizer penalty and improves fitness stability
    return DECAYLINEAR(dampened_factor, 35)