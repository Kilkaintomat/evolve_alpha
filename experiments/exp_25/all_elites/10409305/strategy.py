from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # Calculate overnight gap and intraday return for microstructure alpha
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)

    # Use Parkinson range as volatility scalar to favor stable trends over noisy ones
    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2) + 1e-9)

    # Volume conditioning: Scale signal by relative volume to improve robustness against low-liquidity noise
    # This ensures that higher-conviction, higher-volume moves receive more weight
    rel_vol = vol / (vol.rolling(20).mean() + 1e-9)

    # Combine components: gap and momentum relative to volatility and scaled by volume
    # The interaction prioritizes trends with high conviction (price move) relative to noise
    signal = (overnight_gap + intraday_ret) * rel_vol / (parkinson + 1e-9)

    # Smoothing: Use EMA(30) to significantly reduce signal turnover and align with T+1 execution
    # This balances responsiveness with the turnover penalty incurred by frequent re-ranking
    smoothed_signal = EMA(signal, 30)

    # Final cross-sectional normalization ensures stability and satisfies book constraints
    return ZSCORE(smoothed_signal)