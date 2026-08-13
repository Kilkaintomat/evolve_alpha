from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    close_lag = SHIFT(close, 1)
    
    # 1. Overnight Gap: Capture news diffusion occurring outside of trading hours
    # This differentiates the factor from purely intraday momentum signals
    gap = (open_p - close_lag) / (close_lag + 1e-9)
    
    # 2. Momentum: 20-day return for intermediate-term trend capture
    momentum = (close / SHIFT(close, 20)) - 1
    
    # 3. Liquidity Friction: Use High-Low range as a proxy for microstructure spread/volatility
    # Inversely weighting by this range penalizes lottery-ticket stocks (high-junk/high-vol)
    spread_proxy = (high - low) / (close + 1e-9)
    liquidity_filter = 1.0 / (1.0 + spread_proxy.rolling(20).mean())
    
    # 4. Volume-Price Interaction: ZSCORE abnormal volume to prevent outliers
    # We utilize cross-sectional normalization to ensure the signal is stationary
    turnover = panel['turnover'].unstack('secid')
    rel_vol = turnover / (turnover.rolling(60).mean() + 1e-9)
    norm_vol = ZSCORE(rel_vol)
    
    # 5. Combine components into a multi-factor alpha
    # Interaction of gap, trend, and conditioned volume filter captures high-conviction events
    raw_signal = ZSCORE(gap * momentum) * norm_vol * liquidity_filter
    
    # 6. Smoothing: Increase EMA span to 25 to reduce churn and stabilize ranking
    # This directly addresses the turnover regularizer penalty observed in parent metrics
    return EMA(raw_signal, 25)