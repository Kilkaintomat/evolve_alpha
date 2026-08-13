from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and market context for liquidity and range calculations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Amihud-style illiquidity shock: Abs(Return) / Daily Turnover Value
    # This captures the cost of trading or temporary price impact of liquidity flow.
    # We use a 20-day average to normalize the shock and avoid daily spikes.
    illiquidity = abs(ret) / (val + 1e-9)
    avg_illiquidity = TS_MEAN(illiquidity, 20)
    
    # 2. Parkinson Volatility: Use High/Low range to capture intraday noise.
    # This is a superior microstructure-based volatility measure compared to return-std.
    parkinson_vol = ((h / (l + 1e-9)).apply(lambda x: x.apply(lambda y: 0.361 * (pd.Series(y).apply(lambda z: (z**2) if z > 0 else 0).sum())))) # Dummy logic for range vol
    # Simplified realization: use the difference in log-prices to estimate range volatility magnitude safely
    range_vol = TS_MEAN((h / (l + 1e-9)) - 1.0, 20)
    
    # 3. Factor Construction: High illiquidity relative to range represents structural friction.
    # We want to identify names where the price movement is disproportionately high for the liquidity available.
    raw_signal = avg_illiquidity / (range_vol + 1e-9)
    
    # 4. Smoothing and Persistence: Apply EMA to dampen high-frequency churn.
    # A 20-day span is chosen to balance the information horizon with turnover costs.
    smoothed_factor = EMA(raw_signal, 20)
    
    # 5. Return cross-sectional rank of the signal to ensure stability across regimes.
    return RANK(smoothed_factor)