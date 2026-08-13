from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data frames
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate volume-weighted price pressure: (c-l)/(h-l). 
    # Use 1e-6 to avoid division by zero if high=low.
    pressure = (c - l) / (h - l + 1e-6)
    pressure = pressure * v
    
    # Smooth the signal using a 63-day EMA to capture slower structural trends 
    # and reduce turnover penalty significantly.
    smooth_signal = EMA(pressure, 63)
    
    # Calculate returns for residualization.
    ret = panel['ret'].unstack('secid')
    
    # Beta-neutralize the signal by residualizing against IMOEX returns. 
    # This isolates idiosyncratic alpha and improves B2_net_pnl.
    beta = REGBETA(ret, mkt, 250)
    beta_lagged = beta.shift(1)
    
    # Calculate residual alpha: observed signal adjusted by its market beta.
    # Subtracting market beta correlation keeps the factor market-residual.
    # Using ZSCORE or simple centering helps in ranking.
    alpha = smooth_signal - (beta_lagged * mkt)
    
    return alpha