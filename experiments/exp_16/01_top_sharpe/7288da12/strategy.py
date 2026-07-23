from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create wide (begin x secid) frame for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Residualize returns using 63-bar beta to isolate idiosyncratic performance,
    # ensuring the signal is beta-neutral and less correlated with market-wide momentum.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Calculate liquidity intensity: abnormal volume relative to 63-day trend.
    # Using a ratio of volume to its EMA avoids sensitivity to absolute volume levels.
    v_ema = EMA(vol, 63)
    liquidity_surge = vol / (v_ema + 1e-12)
    
    # Calculate rolling volatility of residual returns to normalize the signal.
    # This prevents high-volatility, noisy names from dominating the top-10 strategy.
    rolling_vol = resid_ret.rolling(63).std()
    
    # Define signal as the product of idiosyncratic return and liquidity surge,
    # normalized by realized volatility. This intensity-based measure filters for 
    # conviction-driven trends while controlling for asset-specific risk.
    factor = (resid_ret * liquidity_surge) / (rolling_vol + 1e-12)
    
    # Smooth with a 45-bar EMA window to improve responsiveness compared to 63,
    # while maintaining stability and keeping signal_turnover_ann within acceptable limits.
    return EMA(factor, 45)