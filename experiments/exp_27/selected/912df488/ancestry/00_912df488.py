from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Beta-Residual return to isolate stock-specific skill
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Volume-Weighted Price Pressure
    # Measures if the stock is closing significantly above or below its average price
    # A positive signal indicates institutional accumulation
    price_pressure = (close - vwap) / (close + 1e-9)
    
    # 3. Volatility-Adjusted Momentum
    # Multiplicative interaction ensures only high-conviction momentum is captured
    # Volatility (rolling 20-bar STD) acts as a dampener for noisy price moves
    vol = resid_ret.rolling(20).std()
    raw_signal = resid_ret * price_pressure / (vol + 1e-9)
    
    # 4. Volume-Liquidity Interaction
    # Weighting the signal by relative volume to focus on liquid, institutional-grade moves
    # This filters out idiosyncratic small-cap noise that plagues turnover
    rel_vol = value / value.rolling(60).mean()
    signal = raw_signal * rel_vol
    
    # 5. Temporal Smoothing (15-bar EMA)
    # Short-window EMA balances signal decay (3-5 days) with cost-effective turnover
    smoothed = EMA(signal, 15)
    
    # 6. Final Cross-Sectional Ranking
    # Rank-based scaling provides a stable input for the neutral book generator
    return RANK(smoothed)