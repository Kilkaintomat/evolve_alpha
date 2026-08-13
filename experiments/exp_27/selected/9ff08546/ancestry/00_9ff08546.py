from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing data for microstructure and momentum analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Component: Corwin-Schultz spread proxy
    # Captures liquidity frictions which are independent of price momentum
    hl_ratio = (np.log(high / low)**2)
    spread = hl_ratio.rolling(20).mean()
    
    # 2. Momentum Component: 252-day price change to capture slow structural trends
    momentum = (close / close.shift(252)) - 1
    
    # 3. Liquidity-conditioned signal
    # The spread interacts with momentum to isolate friction-driven trend persistence
    raw_signal = momentum / (spread + 1e-6)
    
    # 4. Smoothing: 180-bar DECAYLINEAR to suppress noise and lower signal turnover
    # This matches institutional holding periods and reduces turnover regularizer penalty
    smoothed = DECAYLINEAR(raw_signal, 180)
    
    # 5. Final output: ZSCORE normalization preserves relative signal strength
    # This is more robust for beta-neutral projection than simple ordinal RANK
    return ZSCORE(smoothed)