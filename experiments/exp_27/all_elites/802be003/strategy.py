from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and macro context for the alpha signal
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Divergence: Price vs VWAP shows institutional absorption/pressure
    # Use 10-day EMA to smooth out intraday noise and improve persistence
    divergence = EMA((c - vwap) / vwap, 10)
    
    # Liquidity scaling: Normalize by the 60-day median turnover to penalize transient spikes
    # and focus on structural liquidity participants
    med_val = val.rolling(60).median()
    adj_liquidity = val / med_val.replace(0, np.nan)
    
    # Base alpha captures the structural price pressure scaled by relative liquidity
    base_alpha = RANK(divergence) * RANK(adj_liquidity)
    
    # Macro-condition: Align factor with the 20-day trend of USDRUB
    # This shifts the signal sign based on local currency regime (risk-on/risk-off)
    fx_trend = usdrub.pct_change(20).apply(np.sign)
    
    # Final signal is smoothed and sign-adjusted by macro trend
    # Smoothing via EMA(20) forces lower turnover and better autocorrelation
    return EMA(base_alpha * fx_trend, 20)