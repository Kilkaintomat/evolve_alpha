from __future__ import annotations
import pandas as pd
from helper import REGBETA, ZSCORE, SHIFT, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Use 60-bar beta for regime adaptation
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Liquidity anomaly: Use turnover ratio normalized by price as a proxy for microstructure friction
    # This is more robust than simple VWAP divergence which is often noisy
    liquidity_proxy = turnover / (close + 1e-9)
    
    # Combine idiosyncratic return with liquidity proxy
    # Alpha combines momentum reversal with liquidity pressure
    alpha_raw = RANK(resi_ret) - RANK(liquidity_proxy)
    
    # Use DECAYLINEAR to smooth the path and reduce turnover
    # 120 bars provides a more stable ranking compared to 40-bar EMA
    smoothed_signal = DECAYLINEAR(alpha_raw, 120)
    
    # Final cross-sectional ranking to ensure neutrality and stability
    return ZSCORE(smoothed_signal)