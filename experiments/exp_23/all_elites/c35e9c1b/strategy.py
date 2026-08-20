from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume data for microstructure metrics
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Parkinson Range Volatility captures intraday volatility without gap bias;
    # ZSCORE normalize early to prevent dominance by high-volatility regimes.
    parkinson = ZSCORE(np.log(h / (l + 1e-9)) ** 2)

    # Amihud illiquidity proxy using RANK to neutralize outliers and spikes in abs(returns);
    # Volume is added to denominator to capture liquidity friction.
    amihud = ZSCORE(RANK(ret.abs()) / (RANK(v) + 1e-6))

    # Volume-price trend capture: diverges when price moves are not supported by volume.
    # Using a 20-bar correlation to measure the strength of the move-liquidity connection.
    price_vol_trend = ZSCORE(CORR(ret, v, 20))

    # Combine microstructure and trend signals.
    # The trend component adds a directional bias to the illiquidity anomaly.
    combined_signal = parkinson * amihud * price_vol_trend

    # Apply DECAYLINEAR with a reduced window (25) to increase responsiveness 
    # to recent regime shifts while maintaining sufficient signal stability.
    smoothed = DECAYLINEAR(combined_signal, 25)

    # Final cross-sectional normalization ensures pure Alpha and Rank stability.
    return ZSCORE(smoothed)