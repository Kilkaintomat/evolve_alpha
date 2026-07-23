from __future__ import annotations
import pandas as pd
from helper import TS_RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Using adj_close to avoid dividend-related jumps
    price = panel['adj_close'].unstack('secid')
    # Using volume for liquidity/flow signal
    volume = panel['volume'].unstack('secid')
    
    # Calculate raw returns, then use as a base for momentum
    returns = price.pct_change()
    # Normalize volume influence using cross-sectional rank (period 60)
    # This prevents high-liquidity names from skewing the rank distribution
    vol_rank = TS_RANK(volume, 60)
    
    # Combine return and volume flow signal
    # Using volume rank as a multiplier for momentum to emphasize heavy-flow moves
    raw_signal = returns * vol_rank
    
    # Apply DECAYLINEAR smoothing over a 150-bar window
    # This ensures the signal is 'slow and smooth' as required for low turnover
    # DecayLinear provides better rank-autocorrelation than standard EMA
    factor = DECAYLINEAR(raw_signal, 150)
    
    # Return the wide factor matrix
    return factor