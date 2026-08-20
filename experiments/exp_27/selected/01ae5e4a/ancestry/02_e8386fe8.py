from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate Parkinson range volatility as a robust proxy for daily price movement magnitude
    # ln(H/L)^2 captures intraday volatility without the noise of overnight gaps
    log_range = (high / low).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (y**2) / (4 * 2.302585)))
    vol = log_range.rolling(20).mean().pow(0.5)
    
    # Calculate return and residualize against market to ensure beta-neutrality
    # Using a 250-bar lag for beta estimation to avoid look-ahead and ensure stability
    ret = close.pct_change()
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta.shift(1) * mkt
    
    # Liquidity-conditioned signal: amplify high-conviction trends where volume supports the move
    # Inverse turnover acts as a dampener on noisy, illiquid price signals
    liquidity_weight = 1.0 / (turnover.rolling(60).mean() + 1e-6)
    signal = (resid_ret / (vol + 1e-6)) * liquidity_weight
    
    # Smooth the signal with EMA to reduce churn and maintain low turnover costs
    # EMA(30) balances responsiveness to new information with required ranking stability
    smoothed = EMA(signal, 30)
    
    # Return cross-sectional rank for stable long-short book construction
    return RANK(smoothed)