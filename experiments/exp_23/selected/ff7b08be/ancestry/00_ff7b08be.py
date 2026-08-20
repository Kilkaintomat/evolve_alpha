from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and market data for residualization
    # Unstacking ensures cross-sectional alignment for calculation
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate raw recency of the high over 30 bars
    # Alpha158-style feature to capture breakout recency
    raw_signal = IMAX(h, 30) / 30
    
    # Replace standard deviation with Parkinson volatility for more robust regime sensitivity
    # Parkinson captures intraday range (high-low) which is better for noise filtering
    parkinson_vol = (np.log(h) - np.log(l))**2
    # Use EMA-like rolling mean of Parkinson vol to estimate local volatility floor
    vol_adj = raw_signal / (parkinson_vol.rolling(60).mean().pow(0.5) + 1e-12)
    
    # Residualize against the market to isolate idiosyncratic alpha
    # REGBETA captures the sensitivity to IMOEX, ensuring beta-neutrality
    beta = REGBETA(ret, mkt, 250)
    residuals = ret - beta.shift(1) * mkt
    
    # Use relative volume as a filter to ensure signal robustness
    # Forces the factor to lean into liquid, high-conviction moves
    rel_vol = vol / vol.rolling(60).mean()
    
    # Combine the volatility-adjusted breakout with residualized returns and volume validation
    # Use a rolling mean of residuals to capture momentum trend quality
    raw_composite = vol_adj * residuals.rolling(20).mean() * rel_vol
    
    # Apply DECAYLINEAR to smooth the factor and improve persistence over time
    # This reduces signal turnover and improves the RankICIR by reducing noise
    final_factor = DECAYLINEAR(raw_composite, 10)
    
    return final_factor