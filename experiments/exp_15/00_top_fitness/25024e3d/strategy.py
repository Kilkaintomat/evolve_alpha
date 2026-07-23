from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data to cross-sectional frames for vectorization
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # Calculate idiosyncratic (residual) returns by removing IMOEX beta
    # 90-bar window provides a stable estimate of market sensitivity
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Calculate volume-based confirmation signal
    # Relative volume helps filter out moves that lack institutional participation
    rel_vol = vol / vol.rolling(60).mean()
    
    # Combine the residual return with volume confirmation
    # This interaction favors names with consistent idiosyncratic growth on high volume
    raw_signal = resid_ret * rel_vol
    
    # Smooth the signal across time to ensure low turnover
    # 180-day DECAYLINEAR enforces persistence and reduces book churn
    factor = DECAYLINEAR(raw_signal, 180)
    
    # Return the wide cross-sectional factor matrix for ranking
    return factor