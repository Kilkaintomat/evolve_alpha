from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, RANK, EMA, DECAYLINEAR
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide frames for vector operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Price Pressure: Intraday mean reversion proxy (Close vs VWAP)
    # Captures microstructure pressure where close deviates from the volume-weighted average
    price_pressure = (close / vwap) - 1

    # 2. Volatility Normalization: Parkinson Range (20-day window)
    # Normalizing by 20-day range volatility reduces signal sensitivity to transitory spikes
    vol_norm = 1.0 / ((high / low).rolling(20).mean() + 1e-12)

    # 3. Liquidity Shock: Continuous volume contraction ratio
    # Instead of a binary filter, we measure the magnitude of daily volume reduction
    # Using a 60-day decay to normalize volume trends
    v_delta = volume - SHIFT(volume, 1)
    vol_contraction = -v_delta / (volume.rolling(60).mean() + 1e-12)

    # 4. Integrate components into raw alpha signal
    # Combining price-vwap pressure, continuous liquidity contraction, and vol-normalization
    raw_signal = price_pressure * vol_contraction * vol_norm

    # 5. Temporal Aggregation: DECAYLINEAR (63-day)
    # Using a 63-day window balances recency-weighting with signal persistence to target lower turnover
    smoothed = DECAYLINEAR(raw_signal, 63)

    # 6. Rank: Cross-sectional stability
    # Standardizes values to uniform distribution, crucial for stable long-only book
    return RANK(smoothed)