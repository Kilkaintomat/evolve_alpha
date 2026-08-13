from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, SHIFT, EMA, HIGHDAY, LOWDAY, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core pricing components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Parkinson-range volatility: More stable microstructure friction proxy than simple std
    # Measures the intraday range, providing a cleaner normalization factor for pressure
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    smooth_parkinson = EMA(parkinson_vol, 20)

    # 2. VWAP divergence: Normalized by the range-vol to isolate anomalous microstructure pressure
    pressure = (vwap - c) / (smooth_parkinson + 1e-6)

    # 3. Macro-Conditioned Momentum: Scaling momentum by USDRUB trend to perform regime-switching
    # Use USDRUB returns as a multiplier to condition momentum on macro-environment volatility
    usdrub_ret = usdrub.diff(5)
    momentum = (c / SHIFT(c, 21) - 1.0)
    regime_momentum = momentum * usdrub_ret

    # 4. Non-linear interaction: Multiply signals rather than additive sum to prevent signal dilution
    # This forces the factor to selectively weight high-conviction signals
    raw_signal = RANK(pressure) * RANK(regime_momentum)

    # 5. Persistence Optimization: 10-bar EMA provides quick reactions to alpha decay
    # Balances signal freshness (decay horizon ~13 bars) against churn costs
    smoothed_alpha = EMA(raw_signal, 10)

    # Final cross-sectional ranking ensures stable long-only book selection
    return RANK(smoothed_alpha)