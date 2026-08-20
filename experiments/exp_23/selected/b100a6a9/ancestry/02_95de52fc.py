from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Captured via high/low log ratio to identify execution stress
    hl_ratio = np.log(high / (low + 1e-6))
    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 2. Liquidity Premium: Amihud illiquidity proxy
    # Identifies expensive, illiquid names that should be avoided
    amihud = ret.abs() / (val + 1e-6)
    liq_cost = amihud.rolling(20).median()

    # 3. Dynamic Alpha: Residual momentum over a 50-day window
    # Shortened window improves responsiveness to recent market regimes
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 50)

    # 4. Overnight Gap: Anomalous behavior between sessions
    # Captures microstructure inefficiencies (mean reversion or drift)
    gap = np.log(open_p / (close_prev + 1e-6))

    # 5. Regime Scaling: Parkinson range volatility dampening
    # Replaces macro FX proxy with stock-specific volatility
    parkinson = np.log(high / (low + 1e-6))**2
    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))

    # 6. Composite signal integration
    # Combining momentum, liquidity costs, and gap effects, weighted by volatility
    raw_signal = (momentum - 0.3 * liq_cost - 0.2 * spread + 0.2 * gap) * vol_gate
    
    # 7. Final responsive smoothing (EMA 5) and normalization
    # Balancing information decay and signal turn
    smoothed_signal = EMA(raw_signal, 5)
    
    # Final cross-sectional ranking to ensure consistent long-only book harness interface
    return RANK(ZSCORE(smoothed_signal))