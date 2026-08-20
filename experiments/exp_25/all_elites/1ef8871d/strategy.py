from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, SIGN, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    # Using adj_close for returns and close for price-level microstructure signals
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP vs Close divergence
    # Measures execution inefficiency; 60-bar EMA provides a baseline for mean-reversion tendencies
    vwap_divergence = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Amihud Liquidity Signal: Price impact cost proxy
    # Filters out names with disproportionate price moves relative to ruble turnover
    amihud = (abs(ret) / (val + 1e-9)).rolling(60).mean()
    
    # 3. Macro Regime Tilt: USDRUB trend alignment
    # Captures broad-market regime sensitivity using a 60-bar trend signal
    regime_tilt = SIGN(usdrub - EMA(usdrub, 60))
    
    # 4. Composite Alpha Construction
    # Use additive ranking to prevent extreme noise and improve signal rank-stability
    # Subtracting liquidity cost from divergence-based momentum
    raw_alpha = (RANK(vwap_divergence) - RANK(amihud)) * regime_tilt
    
    # 5. Volatility Adjustment
    # Normalize by trailing standard deviation to dampen exposure during high-volatility periods
    # This stabilizes the signal and reduces drawdown depth
    alpha_vol_adj = ZSCORE(raw_alpha) / (TS_STD(raw_alpha, 20) + 1e-9)
    
    # 6. Stability Gate: Use 120-bar EMA
    # Increases signal autocorrelation to meet the low-churn requirements
    smoothed_alpha = EMA(alpha_vol_adj, 120)
    
    # Final cross-sectional ranking
    return RANK(smoothed_alpha)