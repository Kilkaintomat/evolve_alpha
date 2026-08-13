from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and turnover (volume/shares_out proxy needed)
    # Using vwap vs close to assess microstructure pressure
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    
    # Calculate intraday gap normalized by turnover to isolate liquidity-driven sentiment
    # This mitigates noise from low-liquidity bars that hurt RankIC
    gap = (o - c) / (t + 1e-9)
    
    # Apply cross-sectional ZSCORE to stabilize signal distribution before decay
    # Ensuring consistent cross-sectional signal magnitude improves ranking stability
    norm_gap = ZSCORE(gap)
    
    # Use DECAYLINEAR to smooth the alpha over 20 days
    # This structural smoothing reduces autocorrelation/churn and improves Sharpe
    # 20-day window is chosen to capture intermediate-term reversal dynamics
    final_factor = DECAYLINEAR(norm_gap, 20)
    
    # Final ranking for the long-only book, abstain via NaN where factor is undefined
    return RANK(final_factor)