import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame):
    # 1. Prepare inputs (unstack to wide frames)
    close = panel['adj_close'].unstack()
    mkt_ret = panel['mkt_ret'].unstack()
    ret = panel['ret'].unstack()

    # 2. Estimate Beta and Residual Returns (Idiosyncratic component)
    # We use a 250-bar window (approx 25 trading days) for beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    # Residual return: ret_t - beta_{t-1} * mkt_ret_t
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Calculate Idiosyncratic Volatility (IVOL)
    # Rolling standard deviation of residuals
    ivol = TS_STD(res_ret, 60)

    # 4. Volatility Compression Factor
    # Ratio of short-term IVOL to medium-term IVOL
    # A low ratio implies the stock is in a 'coiled' state (compression)
    ivol_ratio = TS_MEAN(ivol, 10) / TS_MEAN(ivol, 60)
    
    # 5. Directional Component
    # Use the sign and magnitude of recent residual returns to determine direction
    # We apply a decay to emphasize the most recent price action within the compression
    res_mom = DECAYLINEAR(res_ret, 20)

    # 6. Regime Filter: Focus on the compression state
    # We want to go long/short when volatility is compressing (ratio < 1)
    # The signal strength increases as compression tightens
    compression_strength = 1.0 / (ivol_ratio + 0.01)

    # 7. Final Factor Construction
    # Combine directional conviction with the compression strength
    # Cross-sectionally rank the components to ensure scale stability
    raw_alpha = res_mom * compression_strength
    
    # Apply a cross-sectional Z-score to the result to provide magnitude units
    # required by the signal magnitude allocation logic.
    alpha = ZSCORE(raw_alpha)

    return alpha