from __future__ import annotations
import pandas as pd
from helper import TS_CORR, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract key data for microstructure and volatility analysis
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # 1. Volatility normalization: stabilize returns across market regimes to boost Martin_recency
    # Using a 20-day rolling window to capture recent realized volatility
    vol_norm = r / (TS_STD(r, 20) + 1e-6)
    
    # 2. Volume-Price Interplay: capture liquidity-informed price trends
    # Correlation between price and volume informs on accumulation/distribution patterns
    price_vol_interplay = TS_CORR(c, v, 20)
    
    # 3. Combine signals: trend intensity modulated by volume-price correlation
    # This hybrid signal looks for volume-confirmed trends rather than raw price levels
    raw_signal = vol_norm * price_vol_interplay
    
    # 4. Smoothing: Apply DECAYLINEAR to reduce signal churn and transaction costs
    # Aiming for higher factor autocorrelation (>0.9) to decrease the turnover penalty
    return DECAYLINEAR(raw_signal, 20)