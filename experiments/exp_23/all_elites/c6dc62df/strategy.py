from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, SHIFT, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Directional Trend Component (Alpha158 logic)
    # Captures 60-day sentiment bias; high autocorr suggests stable trend structure
    up_day = (close > SHIFT(close, 1)).astype(float)
    dn_day = (close < SHIFT(close, 1)).astype(float)
    trend_signal = TS_MEAN(up_day, 60) - TS_MEAN(dn_day, 60)
    
    # 2. Microstructure Component: Volume-Price Pressure
    # Deviation of close from VWAP signals potential mean reversion/liquidity pressure
    # Weighted by volume to ensure significance in price discovery
    price_pressure = (close - vwap) / (vwap + 1e-12)
    liquidity_signal = RANK(price_pressure * volume)
    
    # 3. Overnight Information Leakage
    # Captures the overnight opening gap as an conditional multiplier for the trend
    gap = (open_price - close.shift(1)) / (close.shift(1) + 1e-12)
    
    # 4. Hybrid Signal Construction
    # We combine trend with microstructure and gap, smoothed to reduce turnover
    # The gap acts as a regime filter on top of the long-term directional count
    raw_alpha = (trend_signal + liquidity_signal) * gap
    
    # 5. Decay adjustment to improve recency-weighted RankICIR
    # Smoothing with 30-day linear decay balances trend stability and responsiveness
    smoothed_alpha = DECAYLINEAR(raw_alpha, 30)
    
    # Final ranking for cross-sectional signal generation
    return RANK(smoothed_alpha)