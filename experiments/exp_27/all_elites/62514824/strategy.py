from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Parkinson Range Volatility (20-day)
    # Captures intraday range-based vol, providing a more robust normalization factor than returns
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    parkinson_vol = log_range.rolling(20).mean().pow(0.5) + 1e-9
    
    # 2. Institutional Flow Proxy: Price-Volume Divergence
    # Correlation of returns with volume captures liquidity-driven momentum shifts
    flow = CORR(ret, vol, 20)
    
    # 3. Overnight Information: Gap normalized by range volatility
    # Captures price discovery inefficiencies between markets; scaled by vol to prioritize reliable signals
    overnight_gap = (open_p / close.shift(1)) - 1
    norm_gap = overnight_gap / parkinson_vol
    
    # 4. Composite: Interaction of Flow and Normalized Gap
    # Non-linear interaction targets microstructure alpha by gating flow trends with overnight shocks
    raw_signal = flow * norm_gap
    
    # 5. Tail Concentration: Apply SIGNEDPOWER to amplify extreme signal deciles
    # This forces stronger separation at the tail ends, which improves B2 book performance
    amplified_signal = SIGNEDPOWER(raw_signal, 2)
    
    # 6. Final cross-sectional ranking
    # ZSCORE ensures stable projection into the beta-neutral space
    return ZSCORE(amplified_signal)