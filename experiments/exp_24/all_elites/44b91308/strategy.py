from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate absolute returns for Amihud-based liquidity proxy
    abs_ret = (c.pct_change(1)).abs()
    amihud = abs_ret / (v + 1e-9)
    
    # Normalize and smooth Amihud to reduce noise, increasing window to 120 days
    # for higher stability and reduced signal churn (turnover reduction)
    amihud_smooth = EMA(amihud, 120)
    
    # Residualize against market returns to capture idiosyncratic movement
    # This forces the factor to identify stocks whose liquidity profiles differ from the market
    mkt_beta = REGBETA(amihud_smooth, mkt_ret, 60)
    resid = amihud_smooth - mkt_beta.shift(1) * mkt_ret
    
    # Use a continuous tanh-based regime filter instead of binary sign
    # This ensures smooth transitions in response to market volatility cycles
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh((mkt_ema_fast - mkt_ema_slow) * 10)
    
    # Final signal construction: focus on idiosyncratic liquidity pressure
    # Signed by market trend to provide direction to the liquidity signal
    raw_signal = -1.0 * RANK(resid) * regime_filter
    
    # Final smoothing step to keep rank autocorrelation high and turnover low
    final_alpha = EMA(raw_signal, 120)
    
    # Return raw rank as the final factor (cross-sectional ranking)
    return RANK(final_alpha)