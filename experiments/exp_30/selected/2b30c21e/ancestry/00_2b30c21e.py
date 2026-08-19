from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    # Using adj_close for return calculations and raw close/vwap for microstructure
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Idiosyncratic return: beta-residualized return to remove market-wide noise
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 60)
    resi_ret = ret - beta.shift(1) * mkt_ret
    
    # Microstructure pressure: volume-price divergence
    # This captures deviations from liquidity-weighted average prices
    vwap_divergence = (c - vwap) / (c + 1e-9)
    
    # Combine idiosyncratic return and microstructure pressure
    # Sign is optimized to capture mean reversion in divergence
    raw_signal = RANK(resi_ret) - RANK(vwap_divergence)
    
    # Apply heavy DECAYLINEAR smoothing to enforce persistence and reduce churn
    # 180 bars effectively filters out high-frequency noise that drives up trading costs
    smoothed_signal = DECAYLINEAR(raw_signal, 180)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)