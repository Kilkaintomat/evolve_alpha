from __future__ import annotations
import pandas as pd
from helper import RSQUARE_T, REGBETA, DECAYLINEAR, RANK, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic alpha
    # Using a 60-day window for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Measure trend quality using R-squared of the cumulative residual return
    # This captures the consistency of the idiosyncratic trend
    trend_quality = RSQUARE_T(resid_ret.cumsum(), 60)
    
    # Macro regime filter: use the 10-day trend of USDRUB to sign the signal
    # ZSCORE keeps the influence within a normalized cross-sectional range
    macro_regime = ZSCORE(usdrub.rolling(10).mean().diff(5))
    
    # Combine trend and macro regime components
    raw_signal = trend_quality * macro_regime
    
    # Apply heavy smoothing (120-bar DECAYLINEAR)
    # This enforces structural persistence and reduces trade turnover
    # as suggested by the high-turnover lineage reports
    smooth_signal = DECAYLINEAR(raw_signal.fillna(0), 120)
    
    # Final ranking for the cross-sectional long-short harness
    return RANK(smooth_signal)