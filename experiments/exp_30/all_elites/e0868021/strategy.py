from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, TS_MEAN, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data for cross-sectional analysis
    # c: close, vwap: volume-weighted avg price, ret: total return
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Beta-neutralization using 250-bar window to isolate idiosyncratic returns
    # This mitigates market-wide factor crowding and focuses on stock-specific skill
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Microstructure: Close/VWAP deviation captures short-term liquidity pressure
    # Use a 30-bar DECAYLINEAR to improve information persistence over simple mean
    vp_dev = (c - vwap) / (c + 1e-9)
    vp_signal = DECAYLINEAR(vp_dev, 30)
    
    # Alpha combines the microstructure signal with 90-bar smoothed residual alpha
    # Decoupling windows reduces the collinearity noise seen in previous versions
    alpha = vp_signal * TS_MEAN(beta_neutral_ret, 90)
    
    # Final cross-sectional ranking to enforce the long-only portfolio constraint
    # RANK is robust to outliers and preserves the structural ordering of the signal
    return RANK(alpha)