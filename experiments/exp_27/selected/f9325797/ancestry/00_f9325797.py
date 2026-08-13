from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure and return analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Overnight Gap vs Intraday Return Decomposition
    # Capture overnight vs intraday sentiment shifts to diversify from 252d momentum.
    overnight_ret = (open_p / close.shift(1)) - 1
    
    # 2. Corwin-Schultz spread proxy for liquidity friction
    # Captures microstructure-driven reversals when high/low range is anomalous relative to volatility.
    log_range = (np.log(high / low + 1e-9)**2)
    spread = TS_MEAN(log_range, 20)

    # 3. Liquidity-conditioned reversal signal
    # Use volume to weigh the gap; high volume during gaps often signals institutional participation.
    vol_ma = TS_MEAN(volume, 60)
    rel_vol = volume / (vol_ma + 1e-6)
    
    # Signal: negative relation between overnight moves and subsequent intraday reversal,
    # scaled by liquidity frictions to ensure we only trade efficient liquidity.
    raw_signal = -1 * overnight_ret * rel_vol / (spread + 1e-6)

    # 4. Smoothing: 40-bar window balances signal responsiveness with noise reduction.
    # Significantly more responsive than the previous 180-bar window.
    smoothed = DECAYLINEAR(raw_signal, 40)

    # Final cross-sectional output: ZSCORE for stable beta-neutral projection.
    return ZSCORE(smoothed)