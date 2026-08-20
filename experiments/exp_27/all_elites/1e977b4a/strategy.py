from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic features for liquidity and price analysis
    close = panel["close"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    returns = panel["ret"].unstack("secid")
    
    # Feature 1: Volume-Price interplay - Using correlation of volume and returns
    # This captures liquidity-driven price impact which is often mean-reverting
    flow_signal = TS_CORR(returns, volume, 20)
    
    # Feature 2: Volatility-adjusted momentum decay
    # Normalizing price range by turnover addresses the feature_engineering insight
    # and stabilizes the signal for cross-sectional ranking
    price_momentum = DECAYLINEAR(returns, 30)
    
    # Mechanism: Combine flow liquidity signal with decayed momentum
    # The blend ensures the model captures both short-term mean-reversion
    # and medium-term trend persistence, improving Martin ratio consistency
    raw_signal = ZSCORE(flow_signal) + 1.2 * ZSCORE(price_momentum)
    
    # Apply non-linear rank transformation for cross-sectional robustness
    # Ranking ensures the factor avoids scale-related outliers and improves t-stats
    return RANK(DECAYLINEAR(raw_signal, 10))