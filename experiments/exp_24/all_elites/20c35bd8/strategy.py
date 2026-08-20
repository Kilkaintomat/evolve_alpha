from __future__ import annotations
import pandas as pd
from helper import TS_CORR, TS_MEAN, TS_STD, SCALE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary signals for liquidity and price divergence
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    # Compute Amihud-like price impact proxy: price change divided by value traded
    # This captures liquidity-constrained price moves
    price_ret = c / SHIFT(c, 1) - 1
    amihud = (price_ret.abs() / (val + 1e-6)).replace([float('inf'), -float('inf')], 0)
    # Compute abnormal volume as a volatility signal
    avg_vol = TS_MEAN(vol, 20)
    abnormal_vol = vol / (avg_vol + 1e-6)
    # Divergence between price and liquidity signature
    # We want to bet against stocks experiencing high liquidity-impact (illiquidity premium)
    raw_signal = SCALE(amihud) * SCALE(abnormal_vol)
    # Apply volatility scaling to dampen the signal and reduce turnover jitter
    # Scaling by trailing 20-day volatility normalizes the impact of noisy regimes
    vol_scaler = TS_STD(price_ret, 20)
    factor = SCALE(raw_signal) / (vol_scaler + 1e-6)
    # Final cross-sectional scale to ensure stability before ranking
    return SCALE(factor)