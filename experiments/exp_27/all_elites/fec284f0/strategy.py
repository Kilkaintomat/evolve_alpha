from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Corwin-Schultz spread proxy for microstructure liquidity
    # Uses the ratio of squared high-low ranges to capture bid-ask spread variations
    cs_spread = (np.log(high / low)**2) / (4 * np.log(2))
    
    # 2. Regime Filter: Trend-following on USDRUB to condition signal
    # Captures macro-regime sensitivity for consistency across market phases
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1
    regime_sign = np.sign(usdrub_trend)
    
    # 3. Abnormal Volume: Normalized institutional activity filter
    # Highlights high-conviction trades versus relative liquidity norms
    vol_norm = volume / (TS_MEAN(volume, 60) + 1e-9)
    
    # 4. Synthesize alpha: Combine liquidity proxy with volume conviction
    # Incorporate macro regime sign to rotate the signal logic dynamically
    raw_signal = (cs_spread * regime_sign) * vol_norm
    
    # 5. Temporal smoothing: DECAYLINEAR 40 bars balances responsiveness vs turnover
    # Reduces high-frequency noise from the spread calculation
    smoothed = DECAYLINEAR(raw_signal, 40)
    
    # 6. Final cross-sectional normalization for Beta-neutrality
    # ZSCORE ensures stable distribution for projection against market beta
    return ZSCORE(RANK(smoothed))