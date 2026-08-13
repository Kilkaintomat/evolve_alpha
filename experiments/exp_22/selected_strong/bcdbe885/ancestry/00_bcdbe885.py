from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_RANK, EMA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components: price and volume/liquidity metrics
    c = panel['adj_close'].unstack('secid') # Adjusted for corporate actions to prevent artifacts
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol_ratio = panel['turnover'].unstack('secid') # Daily turnover ratio
    
    # Parkinson Range for volatility scaling
    # Provides a measure of volatility more robust than standard deviation of returns
    parkinson = (h / l).apply(np.log) ** 2
    vol_scaled = EMA(parkinson, 20)
    
    # Momentum component: 20-day relative strength normalized by volatility
    # Using EMA for smoothing reduces signal noise and improves rank autocorrelation
    momentum = (c - EMA(c, 20)) / (EMA(c, 20) * (vol_scaled + 1e-6))
    
    # Liquidity-risk adjustment: penalize high-turnover/unstable liquidity regimes
    # This acts as a stabilizer to prevent the book from crowding into highly liquid/volatile names
    liquidity_filter = TS_RANK(vol_ratio, 20)
    
    # Combine core signal with liquidity adjustment
    # A rank-based approach ensures cross-sectional stability and adherence to liquid names
    factor = RANK(momentum) - 0.5 * RANK(liquidity_filter)
    
    # Return the factor, smoothed to further reduce turnover impact
    return EMA(factor, 5)