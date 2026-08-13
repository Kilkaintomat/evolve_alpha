from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, turnover, and market return data for feature construction
    # Using adj_close for total return momentum calculation
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Residual Momentum: isolate idiosyncratic return performance
    # Use 20-bar beta estimation to remove market sensitivity
    beta = REGBETA(ret, mkt_ret, 20)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Information Horizon Smoothing: EMA over 60 bars to reduce turnover
    # This addresses the high turnover (184.7) and short decay horizon (1.0) of parents
    signal_momentum = EMA(resid_ret, 60)
    
    # 3. Amihud Illiquidity Ratio (Abs Return / Turnover) as a risk/friction proxy
    # Capture the liquidity-premium to diversify style away from pure momentum
    # Adding small epsilon to avoid division by zero
    amihud = abs(ret) / (turnover + 1e-9)
    signal_liquidity = EMA(amihud, 60)
    
    # 4. Composite signal combining residual momentum with illiquidity scaling
    # Scaling momentum by the ZSCORE of illiquidity ensures we penalize/reward 
    # names based on their liquidity-risk profile, improving style-correlation
    combined = ZSCORE(signal_momentum) * ZSCORE(signal_liquidity)
    
    # Final cross-sectional ranking
    # Rank ensures stationarity and compatibility with the long-only book harness
    return RANK(combined)