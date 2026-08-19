from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and market context for residualization
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate beta-residual return to focus on stock-specific alpha
    # Use 250-bar rolling beta as per instructions
    beta = REGBETA(ret, mkt_ret, 250)
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # VWAP-close divergence: captures intraday buying/selling pressure
    # Divergence from VWAP is a classic microstructure signal
    divergence = (close / vwap.replace(0, 1e-6)) - 1.0
    
    # Combine divergence with residualized momentum to capture drift
    # Use a 60-bar window for momentum to match the liquidity decay profile
    momentum = residual_ret.rolling(60).mean()
    factor = divergence * momentum
    
    # EMA smoothing stabilizes the ranking to significantly reduce turnover
    # Window of 60 selected to satisfy the 0.9 autocorrelation goal
    factor_smoothed = EMA(factor, 60)
    
    # Return ZSCORE to provide cross-sectional ranking
    # ZSCORE forces a distribution effective for long-only book construction
    return ZSCORE(factor_smoothed)