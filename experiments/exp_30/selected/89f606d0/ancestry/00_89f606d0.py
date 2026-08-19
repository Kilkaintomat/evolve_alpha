from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for liquidity-conditioned spread analysis
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate Corwin-Schultz spread proxy: log of (high/low)^2 ratio
    # This captures daily price range volatility, a proxy for bid-ask spread
    spread_proxy = (LOG(high / low)) ** 2
    
    # Calculate turnover ratio (relative to 60-bar mean) to identify liquidity regimes
    # Abnormal volume helps filter noise from the raw spread proxy
    turnover_avg = vol.rolling(60).mean()
    abnormal_vol = vol / turnover_avg.replace(0, 1e-6)
    
    # Interaction: Spread proxy weighted by liquidity-regime indicator
    # Stocks with high spreads and low relative volume are often illiquid; reversal is expected
    liquidity_adjusted_spread = spread_proxy * abnormal_vol
    
    # Use DECAYLINEAR to enforce longer-term persistence and reduce turnover churn
    # 60-bar window provides a more stable ranking than short-term EMA
    smoothed_alpha = DECAYLINEAR(-liquidity_adjusted_spread, 60)
    
    # Return ZSCORE to provide a normalized cross-sectional rank for the long-only book
    return ZSCORE(smoothed_alpha)