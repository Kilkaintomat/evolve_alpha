from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Overnight vs Intraday decomposition
    # Captures mean-reversion and drift dynamics distinct from broad trend
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: Vol-adjusted trend persistence
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Dynamic Liquidity Gate: Amihud shock transformation
    # Identifies liquidity-stressed periods to manage the short leg of the B2 book
    amihud = ret.abs() / (turnover + 1e-9)
    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
    liquidity_gate = 1.0 / (1.0 + RANK(norm_amihud))

    # 4. Volatility Scaling: Inverse volatility target to suppress noisy regimes
    vol_gate = 1.0 / (1.0 + RANK(TS_STD(ret, 60)))

    # 5. Synthesis: Combined alpha signal
    # Balanced weights to blend microstructure drift and structural momentum
    raw_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(overnight) - 0.3 * ZSCORE(intraday)) * liquidity_gate * vol_gate

    # 6. Smoothing: Reduced window to 20 days to improve decay horizon
    # Optimization for information horizon vs turnover penalty trade-off
    return RANK(EMA(raw_signal, 20))