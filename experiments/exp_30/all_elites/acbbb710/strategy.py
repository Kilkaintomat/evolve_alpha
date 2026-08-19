from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, TS_MAX, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Use a 60-bar window for beta to adapt to shifts in market regimes
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
    # Using rank to keep the signal distribution consistent and reduce sensitivity to extreme returns
    vwap_divergence = (close - vwap) / (close + 1e-9)
    
    # Distance to rolling 252-day high to capture long-term momentum/reversal
    dist_to_high = close / TS_MAX(high, 252)
    
    # Combine idiosyncratic return, microstructure pressure, and momentum anchor
    # Rank subtraction enforces a consistent distribution
    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence) + RANK(dist_to_high)
    
    # Apply 120-bar EMA smoothing to balance information decay and turnover costs
    # Increased window significantly to reduce turnover regularizer penalty
    smoothed_signal = EMA(alpha_raw, 120)
    
    # Final cross-sectional ranking to ensure neutrality and stable book exposure
    return ZSCORE(smoothed_signal)