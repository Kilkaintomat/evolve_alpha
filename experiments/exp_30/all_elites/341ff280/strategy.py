from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input components for the calculation
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Calculate beta-residual return to focus on stock-specific alpha
    # Using 250-bar window as per standard liquidity and history constraints
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Amihud-style liquidity metric: abs_ret / value_traded
    # This captures the price impact of trading, acting as a structural anomaly
    # Adding small epsilon to avoid division by zero
    amihud = (res_ret.abs()) / (value + 1e-6)
    
    # Define price deviation from the short-term trend (e.g., 9-bar mean)
    # Using ZSCORE to normalize volatility across the cross-section
    price_dev = ZSCORE(adj_close - TS_MEAN(adj_close, 9))
    
    # Interaction: scale the price deviation by liquidity to weight against noise
    # Higher values imply higher price impact (microstructure friction)
    # We use RANK to ensure cross-sectional consistency and reduce noise
    factor = RANK(price_dev * TS_MEAN(amihud, 12))
    
    return factor