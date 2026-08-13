from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Estimate rolling beta over 252 days
    # Captured as a parameter to ensure stationarity in the alpha logic
    beta = REGBETA(ret, mkt, 252)
    
    # Calculate beta-residual returns to isolate idiosyncratic price drivers
    # Prevents riding market momentum and focuses on stock-specific alpha
    residual_return = ret - (beta * mkt)

    # Incorporate FX sensitivity as a macro-context signal
    # Stocks with high sensitivity to USDRUB movements may reflect currency-hedging or trade-linkage anomalies
    fx_shock = (usd - EMA(usd, 20)) / (TS_STD(usd, 20) + 1e-9)
    
    # Interaction between residual returns (relative performance) and FX macro regime
    # We look for stocks diverging from their beta-neutral trend during macro shifts
    raw_signal = residual_return * fx_shock
    
    # Smooth the signal with EMA to enforce low turnover
    # 20-day EMA balances responsiveness with the cost-efficient churn requirements
    smoothed = EMA(raw_signal, 20)
    
    # Rank-neutralize against liquidity (log-turnover) to ensure the signal doesn't
    # simply reflect 'market cap' or 'trading convenience' biases
    log_liq = np.log(turnover + 1e-9)
    final_signal = RANK(smoothed) - RANK(log_liq)
    
    # Return the ranking, abstaining on NaN (as per liquidity constraints)
    return RANK(final_signal)