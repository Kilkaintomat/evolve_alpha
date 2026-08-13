from __future__ import annotations

import pandas as pd
import numpy as np

from helper import ZSCORE, TS_MEAN, TS_CORR, RANK, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume fields
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    
    # Calculate intraday deviation: log of VWAP relative to close to capture price pressure
    # This is a microstructure indicator of institutional liquidity demand
    vwap_dev = np.log(vw / c)
    
    # Calculate 20-day return to capture short-term momentum/reversal
    ret_20 = adj / adj.shift(20) - 1.0
    
    # Interaction: identify stocks with high reversal potential filtered by liquidity (turnover)
    # We use ZSCORE for both to ensure they contribute equally to the final ranking
    # Reversal signal: negative correlation between recent performance and current liquidity-adjusted pressure
    signal = -ZSCORE(ret_20) * ZSCORE(t) + ZSCORE(vwap_dev)
    
    # Return ZSCORE of the final combined signal to maintain cross-sectional stability
    # This keeps factor values bounded and reduces outlier sensitivity
    return ZSCORE(signal)