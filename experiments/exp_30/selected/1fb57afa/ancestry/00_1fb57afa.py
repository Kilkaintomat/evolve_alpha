from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract turnover and price range data for liquidity and volatility analysis
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # Parkinson Range: High/Low volatility estimator for intraday price action
    # This provides a more robust estimate of volatility than simple std(ret)
    parkinson = (high / low).apply(lambda x: x.apply(lambda y: y**2)).rolling(60).mean()
    
    # Abnormal Turnover: Current turnover relative to 60-bar historical mean
    # This detects spikes in volume indicative of institutional liquidity flow
    # Using a 1e-6 epsilon to prevent division by zero in illiquid names
    avg_turnover = TS_MEAN(turnover, 60)
    abnormal_turnover = turnover / (avg_turnover + 1e-6)
    
    # Mechanism: Scale abnormal turnover intensity by inverse intraday volatility.
    # High abnormal turnover in low-volatility regimes often signals high-conviction
    # institutional accumulation or distribution, whereas high-volatility spikes
    # are often just noisy liquidity shocks.
    factor = abnormal_turnover / (parkinson + 1e-6)
    
    # Return the cross-sectional ranking to normalize the factor and
    # ensure robust performance across the liquid universe.
    return ZSCORE(factor)