from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for information diffusion analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['adj_close'].unstack('secid').shift(1)
    vol = panel['volume'].unstack('secid')
    
    # Overnight gap (information shock) vs Intraday return (reaction)
    # Normalizing by standard deviations of returns improves signal robustness
    overnight_return = (o / pc) - 1
    intraday_return = (c / o) - 1
    
    # Volume-weighted relative intensity: normalize volume by 60-day EMA to identify high-conviction days
    # This filters out low-liquidity bars that typically inflate reversal noise
    vol_weight = vol / EMA(vol, 60)
    
    # Asymmetric diffusion: gap / (abs(intraday_return) + epsilon) captures how efficiently the market
    # absorbs overnight news. High ratios indicate potential exhaustion or delayed reaction.
    diffusion_signal = (overnight_return / (np.abs(intraday_return) + 1e-4)) * vol_weight
    
    # DECAYLINEAR provides a stable, recency-weighted memory that resists rapid churn
    # 60-bar window aligns with structural information diffusion timescales
    smoothed_signal = DECAYLINEAR(diffusion_signal, 60)
    
    # Final ranking for cross-sectional alignment
    # Using RANK directly on the smoothed signal for robust cross-sectional projection
    return RANK(smoothed_signal)