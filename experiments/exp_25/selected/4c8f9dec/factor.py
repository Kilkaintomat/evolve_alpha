from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Factor: Decay-stabilized, volatility-weighted liquidity momentum.
    Mechanism: Combines 60-bar momentum and VWAP divergence, both smoothed with DECAYLINEAR
    to reduce turnover, then volatility-weighted to ensure robust contribution.
    """
    # Unstack data into wide format
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate raw components
    momentum = np.log(c / c.shift(60))
    divergence = (c - vwap) / vwap
    
    # Apply DECAYLINEAR to stabilize signal response (Reduces turnover)
    # Window 60 matches the horizon of the momentum calculation
    mom_decay = DECAYLINEAR(momentum, 60)
    div_decay = DECAYLINEAR(divergence, 60)
    
    # Calculate volatility weights to dampen noisy signals
    # Use 20-day trailing volatility as a proxy for signal reliability
    vol_mom = TS_STD(mom_decay, 20)
    vol_div = TS_STD(div_decay, 20)
    
    w_mom = 1.0 / (vol_mom + 1e-6)
    w_div = 1.0 / (vol_div + 1e-6)
    
    # Combine signals: momentum trend and mean-reversion of vwap divergence
    # Signals are rank-centralized and weighted by inverse volatility
    signal = (RANK(mom_decay) * w_mom) - (RANK(div_decay) * w_div)
    
    # Final cross-sectional normalization to maintain factor stability
    return ZSCORE(signal)