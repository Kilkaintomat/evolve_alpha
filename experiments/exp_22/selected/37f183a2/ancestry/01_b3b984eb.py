from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw returns
    ret = adj_c.pct_change(fill_method=None)
    
    # 1. Beta-neutralization: isolate idiosyncratic return
    # REGBETA captures stock sensitivity to market movements per 20-day window
    beta = REGBETA(ret, mkt_ret, 20)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Microstructure: Overnight gap component
    gap = (o / c.shift(1)) - 1.0
    
    # 3. Liquidity proxy: Amihud using ZSCORE for better differentiation of illiquid names
    # ZSCORE instead of RANK provides better tail-sensitivity to extreme liquidity shocks
    amihud = ZSCORE(ret.abs() / (val + 1e-6))
    
    # 4. Momentum component: blend of short-term (20-day) and long-term (252-day) residual trends
    # Long-term trend acts as an anchor for stability, reducing reliance on transient noise
    mom_short = EMA(res_ret, 20)
    mom_long = (adj_c / adj_c.shift(252)) - 1.0
    mom = mom_short + 0.5 * mom_long
    
    # 5. Volatility dampening: Parkinson range (high/low)
    # Uses intraday range as a more sensitive volatility proxy than TS_STD
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_damp = EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5
    
    # 6. Composite construction: combine momentum, gap, and liquidity with vol-scaling
    # Liquidity-conditioned momentum prevents entry into high-impact friction regimes
    liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
    raw_signal = (liq_adj_mom + RANK(gap)) / (vol_damp + 1e-9)
    
    # 7. Final smoothing: Increased decay window to 60 for low-churn signal persistence
    # This balances turnover costs with recency requirements to maximize net fitness
    return DECAYLINEAR(raw_signal, 60)