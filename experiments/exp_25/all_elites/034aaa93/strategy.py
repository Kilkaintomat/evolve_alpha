from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, SIGNEDPOWER, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and volatility analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure pressure: VWAP divergence as proxy for liquidity friction
    vwap_div = (vwap / (close + 1e-9)) - 1.0
    
    # 2. Parkinson Volatility: Capture structural risk using high/low range
    # Parkinson range is a more efficient volatility estimator than returns
    parkinson = (high / (low + 1e-9)).apply(lambda x: x.pow(2)).rolling(20).mean()
    
    # 3. Liquidity conviction: EMA of turnover to weigh the signal
    liq_conviction = EMA(turnover, 20)
    
    # 4. Integrate signals using non-linear interactions
    # Use SIGNEDPOWER to prevent extreme outliers from dominating the cross-section
    # Interactions capture the relationship between liquidity, volatility, and price pressure
    raw_signal = SIGNEDPOWER(vwap_div, 0.5) * SIGNEDPOWER(parkinson, 0.5) * liq_conviction
    
    # 5. Final stabilization: 40-bar smoothing to manage churn
    # Reduced window from 80 to 40 to decrease autocorrelation and capture alpha faster
    smoothed_signal = EMA(raw_signal, 40)
    
    # 6. Rank cross-sectionally for stable long-only book formation
    return RANK(smoothed_signal)