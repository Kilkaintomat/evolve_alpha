from __future__ import annotations
import pandas as pd
from helper import CORR, DECAYLINEAR, RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract returns and volume for price-volume interplay measurement
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate rolling 90-bar price-volume correlation
    # This captures structural liquidity flow rather than transient price noise
    pv_corr = CORR(ret, vol, 90)
    
    # Smooth the signal using a 250-bar DECAYLINEAR window
    # Long-horizon smoothing enforces signal stability, reducing turnover churn
    # consistent with surviving low-turnover, high-fitness factors.
    smoothed_signal = DECAYLINEAR(pv_corr.fillna(0), 250)
    
    # Return cross-sectional rank of the smoothed signal
    # Ranking ensures relative strength is the primary driver of performance
    return RANK(smoothed_signal)