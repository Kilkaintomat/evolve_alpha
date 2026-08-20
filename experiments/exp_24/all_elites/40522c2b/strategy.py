from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_CORR, TS_MEAN, EMA, ZSCORE, RANK, SCALE
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    sector = panel['sector'].unstack('secid')

    # 1. Microstructure Drift: Price vs VWAP
    # Divergence captures mean-reversion tendencies in intraday price discovery
    price_div = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Abnormal Volume with ZSCORE normalization
    # Prevents extreme volume days from washing out price signals
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-9))

    # 3. Flow-Trend Interaction
    # Correlation of price and volume helps identify directionality of microstructure pressure
    pv_corr = TS_CORR(close, vol, 20)

    # 4. Parkinson Volatility normalization
    # Use High/Low range to capture intraday noise risk for stable signal scaling
    parkinson_vol = (high / (low + 1e-9)).rolling(20).mean()
    
    # Integrate signals: Microstructure divergence adjusted by volume pressure and flow trend
    # Dividing by Parkinson vol stabilizes the signal distribution
    raw_alpha = (price_div - abnormal_vol * 0.1) * pv_corr / (parkinson_vol + 1e-9)

    # 5. Industry Neutralization
    # Ensure alpha is not a sector-beta proxy
    neutral = INDNEUTRALIZE(raw_alpha, sector)

    # 6. Persistence Smoothing
    # Extended 90-day decay window reduces turnover to meet recency-weighted fitness goals
    final_signal = DECAYLINEAR(neutral, 90)

    # Output rank for long-only book
    return RANK(final_signal)