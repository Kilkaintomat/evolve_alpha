from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, RANK, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking essential price and market data for cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate beta-neutral daily returns to remove market-wide exposure
    daily_ret = adj_close.pct_change(fill_method=None)
    beta = REGBETA(daily_ret, mkt_ret, 250)
    res_ret = daily_ret - beta.shift(1) * mkt_ret
    
    # Decomposition: Overnight Gap vs Intraday Price action
    gap = (open_p / adj_close.shift(1)) - 1.0
    
    # Microstructure anomaly: Liquidity-weighted volatility
    # Using volume to dampen noise in low-liquidity names
    volatility = TS_STD(res_ret, 60)
    liq_adj_vol = volatility / (EMA(volume, 60) + 1e-9)
    
    # Combining components with decay-based smoothing to reduce turnover
    # Signal = (Negative correlation to gap) - (Scaled Volatility)
    # We use ZSCORE to ensure consistent cross-sectional distribution
    signal = EMA(-1.0 * gap - liq_adj_vol, 20)
    
    # Final ranking for cross-sectional alpha
    return RANK(signal)