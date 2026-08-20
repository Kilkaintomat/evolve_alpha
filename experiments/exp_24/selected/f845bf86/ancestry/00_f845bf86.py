from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, SHIFT, RANK
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Price Pressure: Close to VWAP deviation captures short-term mean reversion
    pressure = (close / vwap) - 1
    
    # 2. Volatility Normalization: Parkinson range (High/Low) is more robust than std dev
    vol_norm = (high / low).rolling(20, min_periods=5).mean()
    
    # 3. Liquidity Anomaly: Incorporate turnover-to-volatility ratio (Amihud proxy)
    # This captures liquidity-beta risks where low-liquidity spikes predict reversals
    liq_risk = turnover / (vol_norm + 1e-9)
    
    # 4. Integrate components: Continous signal rather than binary volume gate
    # Signal intensity scales with price pressure and liquidity risk
    raw_signal = pressure * (1.0 / (liq_risk + 1e-9))
    
    # 5. Smoothing & Ranking: Reduce turnover to meet 10x target
    # DECAYLINEAR window 252 (half-life) enforces the recency-weight/slow-churn goal
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # Apply RANK to ensure cross-sectional stability and neutral output
    return RANK(smoothed_signal)