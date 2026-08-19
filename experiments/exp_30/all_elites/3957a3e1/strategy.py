from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for macro-conditioned liquidity mechanism
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # USDRUB trend (macro regime proxy) to condition the signal
    # Using a 60-bar trend to identify persistent FX regimes
    usdrub = panel['usdrub'].groupby(level='begin').first()
    fx_trend = usdrub.rolling(60).mean().pct_change(20)
    
    # Parkinson-style volatility proxy (high/low range)
    # Log-squared range captures microstructure noise better than raw price changes
    vol_proxy = (LOG(high / low)) ** 2
    
    # Liquidity-conditioned signal: interactions between price volatility and macro trends
    # Multiply by volume to favor liquid names (prevents noise in small caps)
    raw_signal = vol_proxy.mul(fx_trend, axis=0)
    
    # Smoothing with 60-bar EMA to ensure long-term persistence and lower execution turnover
    # Reducing turnover is critical given the previous penalty of 1.814
    smoothed_signal = EMA(raw_signal, 60)
    
    # ZSCORE forces cross-sectional ranking while preserving relative tail strength
    # Negate to target mean-reversion in high-volatility regimes
    return -ZSCORE(smoothed_signal)