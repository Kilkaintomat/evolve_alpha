from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate beta-neutral idiosyncratic return to strip market-wide movement
    # 120-bar beta is chosen to balance responsiveness and stability
    beta = REGBETA(ret, mkt, 120)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Microstructure pressure proxy: volume-weighted divergence
    # High divergence suggests temporary liquidity-driven mispricing
    # Using 1e-9 to prevent division by zero
    vwap_divergence = (close - vwap) / (close + 1e-9)
    
    # Combine idiosyncratic momentum with microstructure reversal
    # RANK ensures signal stability across cross-section
    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence)
    
    # Apply heavy decay linear smoothing to minimize turnover-related costs
    # 120 bars effectively reduces rank churn compared to original 40-bar EMA
    smoothed_signal = DECAYLINEAR(alpha_raw, 120)
    
    # Final cross-sectional normalization for portfolio construction
    return ZSCORE(smoothed_signal)