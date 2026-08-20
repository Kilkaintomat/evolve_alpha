from __future__ import annotations
import pandas as pd
from helper import TS_SUM, EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Price Momentum: 20-day return to capture medium-term trends
    returns = (close / SHIFT(close, 20)) - 1
    
    # 2. Abnormal Volume: Isolate institutional flow from secular growth
    vol_sma = volume.rolling(60).mean()
    abnormal_vol = volume / (vol_sma + 1e-12)
    
    # 3. Risk-scaling: Parkinson range captures intraday noise (volatility)
    # Normalized to the 20-day mean to focus on relative shifts in volatility
    parkinson = (high / (low + 1e-12)).apply(lambda x: x**2 / 4 / 0.693).rolling(20).mean()
    vol_scaler = 1.0 / (parkinson + 0.1)
    
    # Combine: Rank momentum in high-conviction (abnormal volume) and low-noise environments
    # The multiplication targets the interaction of liquidity and price strength
    factor = returns * abnormal_vol * vol_scaler
    
    # 4. Smoothing: EMA reduces signal churn and turnover costs
    # ZSCORE ensures stable cross-sectional ranking
    smoothed = EMA(factor, span=10)
    return ZSCORE(smoothed)