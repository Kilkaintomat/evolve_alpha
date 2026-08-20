from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 3-day window for responsiveness
    hl_ratio = np.log(high / low.replace(0, 1e-8))**2
    spread = hl_ratio.rolling(3).mean()
    
    # 2. Residual Momentum, volatility-adjusted to prioritize consistency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    adj_momentum = resid_ret / (TS_STD(ret, 20) + 1e-9)
    momentum_signal = DECAYLINEAR(adj_momentum, 180)

    # 3. Overnight Return (Gap): Adds non-momentum alpha component
    overnight_ret = np.log(open_p / close_prev.replace(0, 1e-8))
    
    # 4. Amihud Shock: Relative liquidity impact indicator
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 5. Composite Alpha Mechanism: Combining momentum, microstructure, and gaps
    # Weights adjusted to reduce momentum-style dominance and lower style_max_corr
    raw_signal = momentum_signal - 0.3 * RANK(spread) - 0.2 * amihud_shock + 0.3 * ZSCORE(overnight_ret)
    
    # 6. Final smoothing (EMA 25): Significantly reduced turnover relative to parent
    # Balancing information horizon with the regularizer constraint (target < 10x)
    smoothed_signal = EMA(raw_signal, 25)
    
    return ZSCORE(smoothed_signal)