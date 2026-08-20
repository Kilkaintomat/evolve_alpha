from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Capture overnight information (Gap) and intraday friction (Range)
    # Overnight gap captures informational shocks, while range captures volatility.
    gap = (open_p - close.shift(1)) / close.shift(1)
    range_m = (high - low) / close
    
    # 2. Abnormal volume calculation to condition on liquidity
    # Normalizing volume against a 60-day mean reduces sensitivity to outliers
    abn_vol = volume / TS_MEAN(volume, 60)
    
    # 3. Construct signal via decay-weighted rank correlations
    # Using rank-correlations of gaps and ranges against scaled volume
    # This captures how liquidity interacts with price action, smoothing via DECAYLINEAR (60)
    gap_signal = DECAYLINEAR(CORR(RANK(gap), RANK(abn_vol), 60), 60)
    range_signal = DECAYLINEAR(CORR(RANK(range_m), RANK(abn_vol), 60), 60)
    
    # 4. Integrate components with anti-correlated weightings to exploit reversals
    # Reversals are often observed in liquidity-heavy price action
    raw_factor = gap_signal - range_signal
    
    # 5. Final cross-sectional normalization ensures stability and market neutrality
    # ZSCORE is robust for cross-sectional ranking tasks
    return ZSCORE(raw_factor)