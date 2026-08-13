from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data in wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mktr = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure alpha: VWAP deviation captures short-term reversion
    # Using vwap-close / vwap normalizes the pressure signal across price levels
    pressure = (vwap - c) / (vwap + 1e-9)
    
    # 2. Beta-neutralization: remove market-wide sensitivity from returns
    # Use 250-day window to estimate stable beta, shifted to prevent look-ahead bias
    beta = REGBETA(ret, mktr, 250)
    res_ret = ret - beta.shift(1) * mktr
    
    # 3. Combine momentum with microstructure pressure
    # Using residual returns ensures we capture stock-specific trend potential
    # The ZSCORE ensures the combined factor is cross-sectionally stable
    raw_signal = ZSCORE(pressure) * ZSCORE(res_ret.rolling(20).mean())
    
    # 4. Smoothing to reduce turnover
    # EMA with 10-bar decay balances signal responsiveness with turnover constraints
    smoothed = EMA(raw_signal, 10)
    
    # 5. Return ranked cross-sectional order
    # Rank ensures neutral long-only delivery to the simulator
    return RANK(smoothed)