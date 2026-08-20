from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Price-Range normalized price pressure
    # Using (H-L) to normalize for intraday volatility, preventing outlier dominance
    range_vol = (h - l).replace(0, 1e-9)
    price_pressure = ((c - vwap) / range_vol).clip(-5, 5)
    
    # 2. Volume-based anomaly: Abnormal volume pressure
    # Focus on liquidity exhaustion events
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
    liquidity_alpha = price_pressure * abnormal_vol
    
    # 3. Overnight component: Gap return
    # Standard opening gap signal for early-day information diffusion
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    
    # 4. Fusion: Combined signal with focus on price-pressure efficiency
    # Higher weight on liquidity_alpha (price-pressure * vol) for higher RankIC
    raw_alpha = 0.7 * ZSCORE(liquidity_alpha) + 0.3 * ZSCORE(gap)
    
    # 5. Market-Neutralization
    # Filter beta to isolate idiosyncratic stock alpha component (residualization)
    beta = REGBETA(raw_alpha, mkt_ret, 250)
    residual_alpha = raw_alpha - beta.shift(1) * mkt_ret
    
    # 6. Smoothing: 30-bar EMA for responsive signal churn
    # Faster window (30 vs 90) to increase information decay horizon match
    smoothed_alpha = EMA(residual_alpha, 30)
    
    return RANK(smoothed_alpha)